"""Capture saved review inputs and call the unmodified offline verifier."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import signal
import stat
import sys
import tempfile
from urllib.parse import unquote, urlsplit

from evidence import BUNDLE_LIMIT, Packet, Snapshot, Submission, SuppliedFiles, refusal
from goals import GOAL_LIMIT, Goal, canonical
from replay import POLICY, ROOT, Review, ReviewError, bounded_read, digest
from server.lifetime import agrees


def local(uri: str) -> Path:
    part = urlsplit(uri)
    if (part.scheme != "file" or part.netloc not in ("", "localhost") or part.query
            or part.fragment or not part.path.startswith("/")):
        raise ValueError("verification requires a local file URI")
    return Path(unquote(part.path, errors="strict"))


def path(value: str) -> Path:
    if type(value) is not str or not Path(value).is_absolute() or "\0" in value:
        raise ValueError("select a local absolute path")
    return Path(value)


@dataclass(frozen=True)
class Selection:
    command: str
    source: Path
    expect: str
    artifact: Path | None
    bundle: Path | None
    previous: Path | None = None
    previous_expect: Path | None = None
    retain: str = "evidence"
    refresh: bool = False

    @classmethod
    def parse(cls, review: Review, command: str, arg: dict) -> Selection:
        allowed = {"uri", "version", "expect", "artifact", "bundle"}
        if command == "repair":
            allowed.update(("previous", "previousExpect", "retain", "refresh"))
        if set(arg) - allowed:
            raise ValueError("unsupported command option")
        expect = arg.get("expect")
        if type(expect) is not str or (expect not in review.challenges and not expect.endswith(".json")):
            raise ValueError("select a registered challenge or an independent goal .json file")
        if expect not in review.challenges:
            path(expect)
        artifact = path(arg["artifact"]) if "artifact" in arg else None
        bundle = path(arg["bundle"]) if "bundle" in arg else None
        if bundle is not None and (bundle.suffix != ".vproof" or command in ("check", "repair")):
            raise ValueError("select a .vproof for verification or audit")
        if command == "audit" and bundle is None:
            raise ValueError("audit requires an existing bundle")
        if command == "verify" and bundle and (os.path.lexists(bundle) or not bundle.parent.is_dir()):
            raise ValueError("choose a new bundle path in an existing directory")
        old = path(arg["previous"]) if "previous" in arg else None
        question = path(arg["previousExpect"]) if "previousExpect" in arg else None
        retain = arg.get("retain", "evidence")
        refresh = arg.get("refresh", False)
        if type(refresh) is not bool or (refresh and (old or not question)):
            raise ValueError("refresh uses the open source and requires a previous goal")
        source = local(arg["uri"])
        if refresh:
            old = source
        if old or question or "retain" in arg:
            if (old is None or question is None or old.suffix != ".ent" or question.suffix != ".json"
                    or expect in review.challenges or artifact or retain not in ("witness", "evidence")):
                raise ValueError("select previous .ent and .json together for two observation goals")
        return cls(command, source, expect, artifact, bundle, old, question, retain, refresh)


def stamps(paths: tuple[Path, ...]) -> tuple:
    values = []
    for p in paths:
        info = p.stat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("expected regular input files")
        values.append((str(p), info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
    return tuple(values)


@dataclass(frozen=True)
class Inputs:
    selection: Selection
    files: tuple[Path, ...]
    versions: tuple
    supplied: SuppliedFiles
    goal: bytes | None
    imports: tuple[tuple[str, bytes], ...]
    review: str
    previous: tuple[bytes, bytes] | None = None

    @property
    def identity(self) -> str:
        return digest(canonical([self.versions, self.review, self.selection.expect,
                                 self.supplied.hashes(), None if self.goal is None else digest(self.goal),
                                 [(name, digest(data)) for name, data in self.imports],
                                 None if self.previous is None else
                                 [self.selection.retain, *(digest(b) for b in self.previous)],
                                 *(["refresh"] if self.selection.refresh else [])]))

    def unchanged(self) -> bool:
        try:
            return stamps(self.files) == self.versions
        except (OSError, ValueError):
            return False


@dataclass(frozen=True)
class Result:
    report: dict
    bundle: bytes | None

    def write(self, selection: Selection):
        if self.bundle is not None:
            with selection.bundle.open("xb") as out:
                out.write(self.bundle)


class Runner:
    def __init__(self, review: Review, prefix: Path, upstream: Path | None):
        self.review = review
        self.prefix = prefix.resolve()
        self.upstream = upstream
        self.environment = (review.root / "review/inputs.toml", self.prefix / "bin/lean",
                            *(review.root / name for name in review.sources))

    def capture(self, s: Selection, text: str) -> Inputs:
        goal_path = None if s.expect in self.review.challenges else path(s.expect)
        packet = s.bundle if s.command == "audit" else None
        approved = self.review.lock["qristal"]["modules"]
        extra = tuple((n, self.upstream / (n + ".lean")) for n in approved) if self.upstream else ()
        files = self.environment + tuple(p for p in (s.source, goal_path, s.artifact, packet) if p)
        files += tuple(p for p in (None if s.refresh else s.previous, s.previous_expect) if p)
        files += tuple(p for _, p in extra)
        before = stamps(files)
        if Review.load(self.review.root).identity != self.review.identity:
            raise ReviewError("review changed, restart with a prepared installation")
        supplied = SuppliedFiles.read((s.source,), s.artifact, packet)
        if text.encode("utf-8") != supplied.sources[0]:
            raise ValueError("save the exact open text before verification or repair")
        goal = bounded_read(goal_path, "goal", GOAL_LIMIT) if goal_path else None
        previous = None
        if s.previous is not None:
            previous = (supplied.sources[0] if s.refresh else SuppliedFiles.read((s.previous,), None, None).sources[0],
                        bounded_read(s.previous_expect, "previous goal", GOAL_LIMIT))
        installed = tuple((n, bounded_read(p, "import", 4_194_304)) for n, p in extra)
        if any(digest(b) != approved[n] for n, b in installed):
            raise ReviewError("approved import changed")
        if stamps(files) != before:
            raise ValueError("inputs changed during capture")
        return Inputs(s, files, before, supplied, goal, installed, self.review.identity, previous)

    def matches(self, data: Inputs, text: str) -> bool:
        try:
            return data.unchanged() and self.capture(data.selection, text) == data
        except (KeyError, OSError, ReviewError, ValueError):
            return False

    def compare(self, inputs: Inputs, report: dict):
        s = inputs.selection
        if not agrees(s.command, report):
            raise ReviewError("unexpected verdict for command")
        try:
            goal = (Goal.select(self.review, s.expect) if inputs.goal is None
                    else Goal.from_file(inputs.goal))
        except ValueError as exc:
            if report == refusal(self.review, None, s.command, 3, str(exc), {}):
                return
            raise ReviewError("unexpected reply for an invalid goal") from None
        if report.get("goal_sha256") != goal.identity:
            raise ReviewError("different goal in verifier reply")
        files = inputs.supplied
        if "inputs_sha256" not in report:
            # The launcher can refuse a mismatched digest or bundle before replay.
            expected = files.refusal(self.review, goal, s.command, report["code"], report.get("reason"))
            if report != expected:
                raise ReviewError("different supplied files or unexpected fields in launcher refusal")
            return
        text = files.sources[0].decode("ascii")
        if s.command == "audit":
            packet = Packet.read(self.review, goal, files.packet, source=text, artifact=files.artifact)
            item = packet.item
            if report.get("bundle_sha256") != digest(files.packet):
                raise ReviewError("different bundle in auditor reply")
        else:
            item = Submission(goal, text, files.artifact, s.command == "check")
        expected = Snapshot.capture(self.review, item)
        origin = "embedded" if item.artifact is not None and files.artifact is None else None
        if report.get("artifact_origin") != origin:
            raise ReviewError("different image origin in verifier reply")
        if item.artifact is not None and report["approved"]:
            match = "goal SHA-256" if goal.uses_image else self.review.challenges[goal.target]["image"]
            if report.get("matched_image") != match:
                raise ReviewError("missing image comparison in verifier reply")
        if (report.get("inputs_sha256") != expected.identity or report.get("policy") != POLICY
                or report.get("review_sha256") != inputs.review or report.get("lean") != expected.lean
                or report.get("source_sha256") != digest(files.sources[0])
                or report.get("artifact_sha256") != (digest(item.artifact) if item.artifact is not None else None)):
            raise ReviewError("different inputs in verifier reply")

    async def run(self, data: Inputs) -> Result:
        s = data.selection
        with tempfile.TemporaryDirectory(prefix="entalith-request-") as tmp:
            root = Path(tmp)

            def copy(name, content):
                dest = root / name
                dest.write_bytes(content)
                return dest

            files = data.supplied
            source = copy("claim.ent", files.sources[0])
            expect = copy("goal.json", data.goal) if data.goal is not None else s.expect
            command = [sys.executable, "-ISB", ROOT / "bin/entalith", s.command,
                       "--json", "--expect", expect, "--lean-prefix", self.prefix]
            if files.artifact is not None:
                command.extend(["--artifact", copy("image.wasm", files.artifact)])
            if data.imports:
                for name, content in data.imports:
                    copy(name + ".lean", content)
                command.extend(["--imports", root])
            output = root / "result.vproof"
            if s.command == "audit":
                command.extend([copy("input.vproof", files.packet), "--source", source])
            else:
                command.append(source)
                if s.bundle is not None:
                    command.extend(["--bundle", output])
            report = await invoke(command, root)
            self.compare(data, report)
            bundle = None
            if s.command == "verify" and s.bundle and report["approved"]:
                bundle = bounded_read(output, "bundle", BUNDLE_LIMIT)
                if report["bundle_sha256"] != digest(bundle):
                    raise ReviewError("verifier returned a different bundle")
            return Result(report, bundle)


async def invoke(command, cwd: Path) -> dict:
    # The verifier and its parallel compilers have their own process group.
    launch = asyncio.create_task(asyncio.create_subprocess_exec(
        *command, cwd=cwd, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, start_new_session=True))
    try:
        proc = await asyncio.shield(launch)
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=360)
    except BaseException:
        proc = await launch
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await proc.communicate()
        raise
    if proc.returncode not in (0, 1, 2, 3) or not out:
        raise RuntimeError("verification worker stopped")
    report = json.loads(out)
    if report.get("code") != proc.returncode:
        raise RuntimeError("verification worker returned inconsistent status")
    return report
