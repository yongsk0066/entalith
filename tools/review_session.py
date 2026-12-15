"""Reuse compiler products for one trusted review, never a proof or a decision."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import tempfile

from replay import Review, ReviewError, Workspace, digest, module_file


@dataclass(frozen=True, slots=True)
class Build:
    """Observations about the build, kept outside the proof and its input identity."""

    driver: str
    compiled: tuple[str, ...]
    restored: tuple[str, ...]


def _stamp(path: Path) -> tuple[int, ...]:
    info = path.lstat()
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _toolchain(prefix: Path) -> tuple:
    # The installed toolchain (including its standard library and loader) is
    # trusted, as in a clean audit. Never migrate products between installations.
    library = prefix / "lib/lean"
    files = (prefix, prefix / "bin/lean", library, *sorted(library.glob("libleanshared*")))
    return tuple((path, _stamp(path)) for path in files)


def _inspect(root: Path, files: dict[Path, bytes], *, freeze: bool) -> dict:
    """Check the complete private tree, including directories and redirected entries."""
    directories = {Path()}
    for name in files:
        directories.update(name.parents)
    seen = set()
    stamps = {}

    def walk(relative):
        path = root / relative
        info = path.lstat()
        if relative in directories and stat.S_ISDIR(info.st_mode):
            for name in os.listdir(path):
                walk(relative / name)
            mode = 0o500
        elif (relative in files and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
              and info.st_size == len(files[relative]) and path.read_bytes() == files[relative]):
            seen.add(relative)
            mode = 0o400
        else:
            raise ReviewError(f"unexpected or damaged build entry: {relative}")
        if freeze:
            path.chmod(mode)
        stamps[relative] = _stamp(path)
        if stat.S_IMODE(stamps[relative][2]) != mode:
            raise ReviewError(f"unexpected build permissions: {relative}")

    walk(Path())
    if seen != files.keys():
        raise ReviewError("incomplete build inventory")
    return stamps


class ReviewSession:
    """A process-private store scoped to a single review and build recipe.

    Only the installed Lean compiler produces these bytes. Keep neither a
    directory nor a manifest supplied by the editor or a previous invocation.
    The parent, OS, current user and installed toolchain are trusted throughout.
    """

    def __init__(self, review: Review, installed: Path, approved_imports: Path | None = None):
        self.review = review
        self.prefix = installed.resolve(strict=True)
        self.approved_imports = approved_imports
        self._tools = _toolchain(self.prefix)
        self._identity = review.identity
        self._modules: dict[str, bytes] = {}
        self._inventory: tuple = ()
        self._active = False
        self.closed = False

    def close(self):
        self.closed = True
        self._modules.clear()
        self._inventory = ()

    def _check(self):
        if (self.closed or self.review.identity != self._identity
                or Review.load(self.review.root) != self.review):
            raise ReviewError("session review changed or closed")
        if _toolchain(self.prefix) != self._tools:
            raise ReviewError("session toolchain changed")
        if self._inventory != self._contents():
            raise ReviewError("session product inventory changed")

    def _contents(self):
        return tuple((name, digest(data)) for name, data in sorted(self._modules.items()))

    @contextmanager
    def request(self):
        """Serialize requests. A broken build or binding is terminal for this session."""
        if self.closed or self._active:
            raise ReviewError("session is closed or busy")
        self._active = True
        try:
            self._check()
            with tempfile.TemporaryDirectory(prefix="entalith-review-") as tmp:
                invocation = _Invocation(self, Path(tmp))
                yield invocation
                self._check()
        except BaseException:
            self.close()
            raise
        finally:
            self._active = False


class _Invocation(Workspace):
    """A new private snapshot containing only the current selected closure."""

    def __init__(self, parent: ReviewSession, root: Path):
        self.parent = parent
        self.build: Build | None = None
        self.scratch = root / "data"
        self.scratch.mkdir(mode=0o700)
        work = root / "modules"
        work.mkdir(mode=0o700)
        super().__init__(parent.review, work, installed=parent.prefix,
                         approved_imports=parent.approved_imports)
        self.env.update(HOME=str(self.scratch), TMPDIR=str(self.scratch))

    def run_requests(self, requests: list[dict], *, language: bool) -> list[dict]:
        if len(requests) != 1 or self.build is not None or self.built:
            raise ReviewError("expected one independent request in an empty workspace")
        driver = "language.Main" if language else "audit.Main"
        sources = self.sources_for(driver, requests[0]["review"]["moduleName"])
        modules = sources.keys() - {driver}
        restored = modules & self.parent._modules.keys()
        compiled = modules - restored
        for name in sorted(restored):
            path = self.work / module_file(name).with_suffix(".olean")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(self.parent._modules[name])
            path.chmod(0o400)
            self.built.add(name)
        self.compile(sources, main=driver)

        # The entry point runs from source. Its imports and the goal modules
        # are the only compiler products eligible for a subsequent request.
        products = {name: self.parent._modules[name] for name in restored}
        expected = {module_file(name): sources[name] for name in compiled | {driver}}
        for name in compiled:
            path = self.work / module_file(name).with_suffix(".olean")
            if not stat.S_ISREG(path.lstat().st_mode) or not path.stat().st_size:
                raise ReviewError("missing compiler output")
            products[name] = path.read_bytes()
        for name, data in products.items():
            expected[module_file(name).with_suffix(".olean")] = data
        before = _inspect(self.work, expected, freeze=True)
        replies = self.invoke(driver, requests, self.scratch)
        if _inspect(self.work, expected, freeze=False) != before:
            raise ReviewError("build changed during replay")
        self.parent._check()
        self.parent._modules.update(products)
        self.parent._inventory = self.parent._contents()
        self.build = Build(driver, tuple(sorted(compiled)), tuple(sorted(restored)))
        return replies
