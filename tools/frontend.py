"""Install and query the optional Lean analysis process. No proof reuse."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile

from goals import Goal, canonical, decode, fields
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
            # -leanshared selects leanc's shared mode. The executable itself
            # must name the Lean runtime to resolve its symbols on ELF.
            call([toolchain / "leanc", "-O0", "-leanshared", "-Xlinker", "-rpath", "-Xlinker",
                  toolchain.parent / "lib/lean", "-o", "analyzer", *sources, "-lleanshared"],
                 folder, ws.env)
            for generated in sources:
                generated.unlink()
        for entry in modules:
            ws.stage(entry["moduleName"])
        return cls(ws, modules, native)

    @classmethod
    def find(cls, review: Review, folder: Path, prefix: Path) -> Prepared | None:
        """Missing or for another Lean installation is distinct from a damaged manifest."""
        folder = folder.resolve()
        path = folder / "manifest.json"
        if not path.is_file():
            return None
        try:
            manifest = decode(path.read_bytes())
            fields(manifest, {"review", "products", "upstream", "native", "prefix"}, "manifest")
        except ValueError as exc:
            raise ReviewError("invalid analysis manifest, prepare a new installation") from exc
        if (manifest["review"] != review.identity or manifest["products"] != _products(folder)
                or type(manifest["upstream"]) is not bool or type(manifest["native"]) is not bool
                or type(manifest["prefix"]) is not str):
            raise ReviewError("analysis installation differs from the prepared review")
        if manifest["prefix"] != str(prefix.resolve()):
            return None
        ws = Workspace(review, folder, installed=prefix)
        return cls(ws, catalogue(review, manifest["upstream"]), manifest["native"])

    @classmethod
    def load(cls, review: Review, folder: Path, prefix: Path) -> Prepared:
        prepared = cls.find(review, folder, prefix)
        if prepared is None:
            raise ValueError("no analyzer for this Lean installation, run entalith-lsp prepare in a new directory")
        return prepared


def prepare(review: Review, folder: Path, prefix: Path, upstream: Path | None,
            *, native: bool = True) -> None:
    """Only this explicit command installs editor inputs. Never replace a directory."""
    folder = folder.absolute()
    if os.path.lexists(folder):
        raise FileExistsError("installation already exists, use --prepared with a new directory")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".prepare-") as tmp:
        stage = Path(tmp) / "installation"
        stage.mkdir(mode=0o700)
        Prepared.stage(review, stage, prefix, upstream, native)
        manifest = {"review": review.identity, "upstream": upstream is not None, "native": native,
                    "prefix": str(prefix.resolve()), "products": _products(stage)}
        (stage / "manifest.json").write_bytes(canonical(manifest) + b"\n")
        # Only the process that reserves the new name can publish. Rename
        # the complete tree over its own empty directory on the same volume.
        folder.mkdir(mode=0o700)
        stage.replace(folder)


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

    async def query(self, text: str, selected: dict | None = None, *, compact: bool = False) -> dict:
        if selected is not None and selected["plan"] != text:
            raise ReviewError("analysis request differs from submitted text")
        async with self.lock:
            try:
                if self.worker is None:
                    await self.start()
                worker = self.worker
                worker.stdin.write(canonical({"text": text, "selected": selected, "compact": compact}) + b"\n")
                await worker.stdin.drain()
                line = await asyncio.wait_for(worker.stdout.readline(), timeout=20)
                if not line:
                    raise RuntimeError("analysis worker stopped")
                result = json.loads(line)
                if result["format"] != "entalith.analysis/1" or result["approved"] is not False:
                    raise RuntimeError("invalid analysis response")
                if compact:
                    # The scanner never splits a token across rows. Restore the
                    # public analysis shape before handing it to any consumer.
                    for row in result["index"]["records"]:
                        number = row["span"]["line"]
                        row["tokens"] = [
                            {"text": word, "span": {"line": number, "column": start, "end_column": end}}
                            for word, start, end in row["tokens"]]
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
        prepared = None
        if args.prepared:
            prepared = Prepared.load(review, folder, prefix)
        elif args.imports is None:
            prepared = Prepared.find(review, folder, prefix)
        if prepared is None:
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
                    # Let the same scanner diagnose non-ASCII edits with or
                    # without a goal. Proof submissions still require ASCII.
                    request = goal.request(review, text, image, check=True)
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
    if study := result.get("sampling"):
        lines.append("preview   " + study["summary"])
        for row in study["candidates"]:
            lines.append(f"{row['span']['line']:>3}  {row['detail']}")
        for record in study["records"]:
            outcome = record.get("refusal") or record["after"]["detail"]
            lines.append(f"{record['span']['line']:>3}  {outcome}")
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
