"""Install and query the optional Lean analysis process. No proof reuse."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile

from evidence import Submission
from goals import Goal, canonical
from replay import (ARTIFACT_LIMIT, PLAN_LIMIT, Review, ReviewError, Workspace, bounded_read,
                    call, digest, imports, installation)


def catalogue(review: Review, upstream: bool) -> list[dict]:
    """Compute a closed environment before receiving the first document."""
    def local(name: str) -> bool:
        if name in review.lock["qristal"]["modules"]:
            return upstream
        if name.split(".")[0] in ("Init", "Lean", "Std"):
            return True
        return all(local(dep) for dep in imports(review.sources[name.replace(".", "/") + ".lean"]))

    return [review.request(key, "")["review"] for key, c in review.challenges.items()
            if local(c["module"])]


def default_dir(review: Review) -> Path:
    return Path.home() / ".cache" / "entalith" / review.identity


def _products(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): digest(p.read_bytes())
            for p in folder.rglob("*") if p.is_file() and p != folder / "manifest.json"}


@dataclass
class Prepared:
    workspace: Workspace
    modules: list[dict]
    native: bool = False

    @classmethod
    def stage(cls, review: Review, folder: Path, prefix: Path, upstream: Path | None,
              native: bool = False) -> Prepared:
        ws = Workspace(review, folder, installed=prefix, approved_imports=upstream)
        modules = catalogue(review, upstream is not None)
        # Link only the installed frontend. Optional user-supplied imports
        # are checked against the lock and staged after the link.
        ws.stage("language.Service", main=not native, emit_c=native)
        if native:
            sources = sorted(folder.rglob("*.c"))
            toolchain = Path(ws.lean).parent
            call([toolchain / "leanc", "-O0", "-leanshared", "-Xlinker", "-rpath", "-Xlinker",
                  toolchain.parent / "lib/lean", "-o", "analyzer", *sources], folder, ws.env)
            for generated in sources:
                generated.unlink()
        for entry in modules:
            ws.stage(entry["moduleName"])
        return cls(ws, modules, native)

    @classmethod
    def load(cls, review: Review, folder: Path, prefix: Path) -> Prepared:
        folder = folder.resolve()
        if not (folder / "manifest.json").is_file():
            raise ValueError("analysis is not installed, run entalith-lsp prepare first")
        manifest = json.loads((folder / "manifest.json").read_bytes())
        if (manifest["review"] != review.identity or manifest["products"] != _products(folder)
                or type(manifest["upstream"]) is not bool or type(manifest["native"]) is not bool
                or manifest["prefix"] != str(prefix.resolve())):
            raise ReviewError("analysis installation differs from the prepared review")
        ws = Workspace(review, folder, installed=prefix)
        return cls(ws, catalogue(review, manifest["upstream"]), manifest["native"])


def prepare(review: Review, folder: Path, prefix: Path, upstream: Path | None,
            *, native: bool = True) -> None:
    """Only this explicit command installs editor inputs. Never replace a directory."""
    folder = folder.absolute()
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    Prepared.stage(review, folder, prefix, upstream, native)
    manifest = {"review": review.identity, "upstream": upstream is not None, "native": native,
                "prefix": str(prefix.resolve()), "products": _products(folder)}
    (folder / "manifest.json").write_bytes(canonical(manifest) + b"\n")


class Analyzer:
    """One serialized analysis channel, independent of all verification jobs."""

    def __init__(self, prepared: Prepared):
        self.prepared = prepared
        self.worker = None
        self.lock = asyncio.Lock()

    async def start(self):
        ws = self.prepared.workspace
        command = ([ws.work / "analyzer"] if self.prepared.native else
                   [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run", "language/Service.lean"])
        self.worker = worker = await asyncio.create_subprocess_exec(
            *command, cwd=ws.work, env=ws.env, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            limit=4_194_304)
        worker.stdin.write(canonical(self.prepared.modules) + b"\n")
        await worker.stdin.drain()
        if await asyncio.wait_for(worker.stdout.readline(), timeout=90) != b"ready\n":
            raise RuntimeError("analysis worker failed to initialize")

    async def query(self, text: str, selected: dict | None = None) -> dict:
        if selected is not None and selected["plan"] != text:
            raise ReviewError("analysis request differs from submitted text")
        async with self.lock:
            try:
                if self.worker is None:
                    await self.start()
                worker = self.worker
                worker.stdin.write(canonical({"text": text, "selected": selected}) + b"\n")
                await worker.stdin.drain()
                line = await asyncio.wait_for(worker.stdout.readline(), timeout=20)
                if not line:
                    raise RuntimeError("analysis worker stopped")
                result = json.loads(line)
                if result["format"] != "entalith.analysis/1" or result["approved"] is not False:
                    raise RuntimeError("invalid analysis response")
                return result
            except BaseException:
                # Do not let a late line satisfy the next query.
                await self.close()
                raise

    async def close(self):
        worker, self.worker = self.worker, None
        if worker is not None:
            if worker.returncode is None:
                try:
                    worker.kill()
                except ProcessLookupError:
                    pass
            await worker.wait()


async def analyze(args, review: Review, goal: Goal | None) -> list[dict]:
    prefix = installation(args.lean_prefix, review)
    folder = args.prepared or default_dir(review)
    with tempfile.TemporaryDirectory(prefix="entalith-analysis-") as tmp:
        if args.prepared or (args.imports is None and folder.is_dir()):
            prepared = Prepared.load(review, folder, prefix)
        else:
            prepared = Prepared.stage(review, Path(tmp), prefix, args.imports)
        analyzer = Analyzer(prepared)
        reports = []
        try:
            image = bounded_read(args.artifact, "artifact", ARTIFACT_LIMIT) if args.artifact else None
            for path in args.inputs:
                raw = bounded_read(path, "source", PLAN_LIMIT)
                text = raw.decode("utf-8")
                request = None
                if goal is not None:
                    request = Submission(goal, text, image, True).request(review)
                result = await analyzer.query(text, request)
                code = result["issues"][0]["code"] if result["issues"] else 0
                result.update(mode="analyze", code=code, source_sha256=digest(raw),
                              review_sha256=review.identity)
                if goal is not None:
                    result.update(goal_sha256=goal.identity)
                reports.append(result)
        finally:
            await analyzer.close()
    return reports


def render_analysis(result: dict) -> str:
    lines = [f"{result['state'].upper()}  {result['grammar']}  {result['binding']}",
             "Analysis only. No proof has been checked."]
    for node in result["applications"]:
        lines.append(f"{node['span']['line']:>3}  {node['state']:<9}  {node['label']} = "
                     f"{node['rule']}  ->  {node['result']}")
        for slot in node["premises"]:
            lines.append(f"     {slot['index']} {slot['slot']}  {slot['required']}  "
                         f"<- {slot['argument'] or '?'}  {slot['state']}")
    for issue in result["issues"]:
        pos = issue["span"]
        lines.append(f"{pos['line']}:{pos['column']}-{pos['end_column']}  {issue['reason']}")
    if "goal_sha256" in result:
        lines.append(f"goal      {result['goal_sha256']}")
    return "\n".join(lines)
