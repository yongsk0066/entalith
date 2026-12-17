"""Reviewer-local Lean imports. Trust the caller's pin, never an adjacent digest."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import file_digest
import os
from pathlib import Path
import platform
import stat
import sys
import tempfile

from goals import canonical
from replay import (POLICY, ROOT, Review, ReviewError, Workspace, digest,
                    imports, installed_reader, module_file, regular_bytes)
from review_session import _inspect


FORMAT = "entalith.installation/1"
LIMIT = 64 * 1024 * 1024
PROFILE = {"observation": ("observation", False), "change": ("change", False),
           "project": ("observation", True), "address": ("address", True),
           "codebook": ("codebook", True), "wasm": ("wasm", False),
           "sampling": ("sampling", False)}
HOST = ("bin/entalith-prepared", "preparation/store.py", "preparation/request.py")


def require(value, reason):
    if not value:
        raise ReviewError(reason)


def stamp(p):
    info = p.lstat()
    return (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def tree(prefix):
    """Also track the interpreter's private modules and dynamically loaded libraries."""
    files = [prefix / "bin/lean"]
    for base, dirs, names in os.walk(prefix / "lib/lean", onerror=fail):
        parent = Path(base)
        for dirname in dirs:
            require(not (parent / dirname).is_symlink(), "redirected Lean import directory")
        files.extend(parent / name for name in names if not name.endswith((".a", ".ilean", ".sig")))
    files.extend(f for f in (prefix / "lib").iterdir() if ".so" in f.name or f.name.endswith(".dylib"))
    return tuple((p, stamp(p), stamp(p.resolve(strict=True))) for p in sorted(files))


def fail(exc):
    raise exc


def fingerprint(prefix, entries):
    def hash_file(item):
        path, _, target = item
        require(stat.S_ISREG(target[4]), "unexpected entry in Lean installation")
        with path.open("rb") as stream:
            return path.relative_to(prefix).as_posix(), file_digest(stream, "sha256").hexdigest()

    # Hash all loadable inputs once per invocation. Check their identity again
    # after replay. The installed toolchain and the local OS remain trusted.
    with ThreadPoolExecutor(max_workers=4) as workers:
        records = list(workers.map(hash_file, entries))
    return digest(canonical([str(prefix), records]))


def recipe(review, profiles, upstream):
    """Derive all paths and dependencies from trusted sources before opening any product."""
    require(profiles and len(profiles) == len(set(profiles)) and set(profiles) <= PROFILE.keys(),
            "select distinct supported profiles")
    require(("address" in profiles) == (upstream is not None), "select --imports exactly for address")
    drivers, sources, products = {}, {}, set()
    for key in profiles:
        name, project = PROFILE[key]
        profile, = (p for p in review.profiles.entries if p.name == name)
        driver = profile.driver(project=project)
        closure = review.resolve(driver, profile.library, upstream=installed_reader(upstream))
        # Multiple profiles may share a driver but select different libraries.
        drivers.setdefault(driver, {})[profile.library] = tuple(closure)
        sources.update(closure)
        products.update(closure.keys() - {driver})
    require(not products.intersection(drivers), "a driver must run from source")
    return drivers, sources, tuple(sorted(products))


def host_identity(review):
    # Detect drift even on the first build. The reviewer must authenticate
    # the checkout independently before running any of this Python code.
    host = [(name, digest(regular_bytes(ROOT / name, LIMIT, nofollow=True))) for name in HOST]
    files = [("review/inputs.toml", review.identity), *host]
    expected = "".join(f"{sha}  {name}\n" for name, sha in files).encode("ascii")
    require(regular_bytes(ROOT / "review/preparation.sha256", 4096, nofollow=True) == expected,
            "preparation inventory differs from the selected review or launcher")
    with Path(sys.executable).open("rb") as stream:
        host.append(("python", file_digest(stream, "sha256").hexdigest()))
    return host


def identity(root):
    # Omit timestamps which change while preparing the new directory.
    info = root.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid() and info.st_mode & 0o077 == 0,
            "expected a private installation")
    return digest(canonical([str(root.resolve(strict=True)), info.st_dev, info.st_ino, info.st_uid]))


@dataclass(frozen=True)
class Context:
    review: Review
    prefix: Path
    profiles: tuple[str, ...]
    upstream: Path | None
    drivers: dict
    sources: dict
    products: tuple
    runtime: tuple
    runtime_hash: str
    host: list

    @classmethod
    def select(cls, review, prefix, profiles, upstream):
        prefix = prefix.resolve(strict=True)
        host = host_identity(review)
        drivers, sources, products = recipe(review, profiles, upstream)
        runtime = tree(prefix)
        return cls(review, prefix, profiles, upstream, drivers, sources, products, runtime,
                   fingerprint(prefix, runtime), host)

    def check(self):
        require(Review.load(self.review.root) == self.review and self.host == host_identity(self.review) and
                recipe(self.review, self.profiles, self.upstream) == (self.drivers, self.sources, self.products),
                "review, host or approved imports changed")
        require(tree(self.prefix) == self.runtime, "installed toolchain changed during use")

    def manifest(self, root, products):
        return canonical(dict(format=FORMAT, review_sha256=self.review.identity, policy=POLICY,
                              installation=identity(root), host=self.host, python=sys.version,
                              platform=[platform.system(), platform.release(), platform.machine(), sys.byteorder],
                              lean=self.review.lock["lean_commit"], runtime_sha256=self.runtime_hash,
                              compiler=["-DwarningAsError=true", "-DautoImplicit=false"],
                              upstream_compiler=["-DwarningAsError=true"],
                              invocation=["-DautoImplicit=false", "-DwarningAsError=true", "--run"],
                              profiles=self.profiles, drivers=self.drivers,
                              sources=[(n, digest(s), imports(s)) for n, s in self.sources.items()],
                              modules=[(n, digest(products[n])) for n in self.products])) + b"\n"


def product(name):
    return module_file(name).with_suffix(".olean")


def inventory(products, manifest):
    return {Path("manifest.json"): manifest, **{product(n): data for n, data in products.items()}}


def prepare(ctx, root):
    """An interrupted directory has no issued pin. Existing directories are never updated."""
    root.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="entalith-prepare-") as tmp:
        work = Path(tmp)
        workspace = Workspace(ctx.review, work, installed=ctx.prefix)
        workspace.compile({n: ctx.sources[n] for n in ctx.products}, main=None)
        products = {n: regular_bytes(work / product(n), LIMIT, nofollow=True) for n in ctx.products}
    manifest = ctx.manifest(root, products)
    expected = inventory(products, manifest)
    for entry in [*(product(n) for n in ctx.products), Path("manifest.json")]:
        path = root / entry
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(expected[entry])
    _inspect(root, expected, freeze=True)
    ctx.check()
    return digest(manifest)


@dataclass(frozen=True)
class Installation:
    root: Path
    context: Context
    pin: str
    modules: dict
    before: dict

    @classmethod
    def load(cls, root, ctx, pin):
        identity(root)
        raw = regular_bytes(root / "manifest.json", 1048576, nofollow=True)
        require(digest(raw) == pin, "installation differs from the reviewer pin")
        modules = {n: regular_bytes(root / product(n), LIMIT, nofollow=True) for n in ctx.products}
        require(ctx.manifest(root, modules) == raw, "installation contents or build context differ")
        before = _inspect(root, inventory(modules, raw), freeze=False)
        return cls(root, ctx, pin, modules, before)

    def check(self):
        ctx = self.context
        ctx.check()
        manifest = ctx.manifest(self.root, self.modules)
        require(digest(manifest) == self.pin and
                _inspect(self.root, inventory(self.modules, manifest), freeze=False) == self.before,
                "installation changed during replay")


class Replay(Workspace):
    """One clean process for one request. No session, verdict or previous kernel."""

    def __init__(self, installed, directory):
        self.install = installed
        ctx = installed.context
        self.scratch = directory / "scratch"
        work = directory / "modules"
        for path in (self.scratch, work):
            path.mkdir(mode=0o700)
        super().__init__(ctx.review, work, installed=ctx.prefix, approved_imports=ctx.upstream)
        self.env.update(HOME=str(self.scratch), TMPDIR=str(self.scratch))
        self.count = 0

    def run_driver(self, driver, requests, *roots):
        ctx = self.install.context
        require(len(requests) == 1 and not self.count and driver in ctx.drivers,
                "expected one request under an installed driver")
        require(len(roots) == 1 and roots[0] in ctx.drivers[driver], "library outside prepared profile")
        names = ctx.drivers[driver][roots[0]]
        require(self.sources_for(driver, *roots) ==
                {name: ctx.sources[name] for name in names}, "different driver dependencies")
        files = {module_file(driver): ctx.sources[driver]}
        for name in names:
            if name != driver:
                files[product(name)] = self.install.modules[name]
        for relative, data in files.items():
            path = self.work / relative
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(data)
        self.count = len(files) - 1
        before = _inspect(self.work, files, freeze=True)
        result = self.invoke(driver, requests, self.scratch)
        require(before == _inspect(self.work, files, freeze=False), "staged products changed during replay")
        return result
