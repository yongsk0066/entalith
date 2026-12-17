"""One saved project snapshot for prediction and optional fresh CLI replay."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
import tempfile

from goals import canonical
from project_files import SCOPE_FILE
from repair.project import Inputs, compare, describe_comparison, describe_forecast, forecast
from replay import ROOT, ImportsRequired, Review, ReviewError, digest, installed_reader
from server.submission import invoke, local, path, stamps


@dataclass(frozen=True)
class Request:
    source: Path
    manifest: Path
    expect: Path
    previous: Path
    replay: bool

    @classmethod
    def parse(cls, arg):
        if (set(arg) != {"uri", "version", "project", "expect", "previous", "replay"}
                or type(arg["replay"]) is not bool):
            raise ValueError("choose a manifest, roots, earlier packet and replay option")
        source, manifest = local(arg["uri"]), path(arg["project"])
        expect, previous = path(arg["expect"]), path(arg["previous"])
        if (source.parent != manifest.parent or source.suffix != ".ent"
                or manifest.suffix != ".json" or expect.suffix != ".json" or previous.suffix != ".vproof"):
            raise ValueError("choose the adjacent project .json, independent roots .json and earlier .vproof")
        return cls(source, manifest, expect, previous, arg["replay"])


@dataclass(frozen=True)
class Impact:
    request: Request
    item: Inputs
    files: tuple[Path, ...]
    versions: tuple
    buffers: tuple
    needs_imports: bool

    @classmethod
    def capture(cls, runner, request, opened):
        manifest, expect, previous = request.manifest, request.expect, request.previous
        item = Inputs.read(runner.review, manifest, expect, previous)
        sources = {manifest.with_name(n + ".ent"): s for n, s in
                   zip(item.project.order, item.project.sources, strict=True)}
        if request.source not in sources:
            raise ValueError("the open file must belong to the selected project")
        files = runner.environment + (manifest, expect, previous, *sources)
        files += tuple(expect.with_name(root.module + ".json") for root in item.selected.roots)
        if not item.selected.scope.exact:
            files += (expect.with_name(SCOPE_FILE),)
        profile = runner.review.profiles.select(item.selected.profile, item.selected.schema)
        try:
            runner.review.resolve(profile.driver(project=True), profile.library)
            needs_imports = False
        except ImportsRequired:
            needs_imports = True
        if needs_imports and runner.upstream:
            for name in runner.review.lock["qristal"]["modules"]:
                entry = runner.upstream / (name + ".lean")
                if entry.exists():
                    files += (entry,)
        before = stamps(files)
        buffers = []
        for doc in opened.values():
            try:
                entry = local(doc.uri)
            except ValueError:
                continue
            if entry in sources:
                if not doc.synchronized or doc.text != sources[entry]:
                    raise ValueError("save all open project modules before predicting impact")
                buffers.append((doc.uri, doc.opened, doc.version))
        if (Review.load(runner.review.root) != runner.review or stamps(files) != before
                or item != Inputs.read(runner.review, manifest, expect, previous)):
            raise ReviewError("project changed during capture")
        return cls(request, item, files, before, tuple(buffers), needs_imports)

    def matches(self, runner, opened):
        try:
            return self.unchanged() and self.capture(runner, self.request, opened) == self
        except (OSError, ReviewError, ValueError, KeyError):
            return False

    def unchanged(self):
        try:
            return stamps(self.files) == self.versions
        except (OSError, ValueError):
            return False

    @property
    def identity(self):
        return digest(canonical([self.item.binding(), self.versions, self.buffers, self.request.replay]))

    async def predict(self, runner, queue):
        result = await forecast(self.item, queue, upstream=installed_reader(runner.upstream))
        return describe_forecast(result)

    def write(self, folder):
        """Stage the captured bytes and canonical questions in private directories."""
        project = self.item.project
        manifest = folder / "project.json"
        manifest.write_bytes(project.manifest)
        for name, source in zip(project.order, project.sources, strict=True):
            (folder / (name + ".ent")).write_bytes(source.encode("ascii"))
        selection = self.item.selected.description()
        roots = folder / "questions"
        roots.mkdir()
        if "scope" in selection:
            (roots / SCOPE_FILE).write_bytes(canonical(selection.pop("scope")))
        for row in selection["roots"]:
            (roots / (row["module"] + ".json")).write_bytes(canonical(row.pop("goal")))
        # The fixed name cannot collide with a module identifier.
        expect = roots / "@roots.json"
        expect.write_bytes(canonical(selection))
        return manifest, expect

    async def compare(self, runner, prediction):
        with tempfile.TemporaryDirectory(prefix="entalith-impact-") as tmp:
            base = Path(tmp)
            manifest, expect = self.write(base)
            command = [sys.executable, "-ISB", ROOT / "bin/entalith", "project", manifest,
                       "--json", "--expect", expect, "--lean-prefix", runner.prefix]
            if self.needs_imports and runner.upstream:
                command.extend(["--imports", runner.upstream])
            # The prior packet and prediction never reach the verifier.
            actual = await invoke(command, base)
            if "modules" not in actual:
                raise ReviewError(actual.get("reason") or "project replay stopped before checking modules")
            return describe_comparison(compare(self.item, prediction, actual))
