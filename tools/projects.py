"""Issue or independently audit one project under a fixed review."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import tempfile

import project_packet as packet
from project_files import Project, Selection, SourceCapture, reading
from project_report import finish, render as render
from replay import (ImportsRequired, Review, ReviewError, Workspace, digest, installation,
                    installed_reader, regular_bytes)


@dataclass(frozen=True, slots=True)
class Submission:
    selected: Selection
    project: Project
    previous: bytes | None = None


def _request(item: Submission, hints: dict, share: bool, intern: bool):
    item.selected.authorize(item.project.order)
    roots = {r.module: dict(contractName=r.contract, raw=r.goal.raw.decode("ascii"))
             for r in item.selected.roots}
    files = [dict(moduleName=n, plan=src, exports=exports, root=roots.get(n), proposals=hints.get(n, []))
             for n, src, exports in zip(item.project.order, item.project.sources,
                                        item.project.exports, strict=True)]
    return dict(files=files, share=share, intern=intern)


def _prepare(scope: dict, items: list[Submission], share: bool, intern: bool):
    profile = items[0].selected.profile
    inputs, priors = [], []
    for item in items:
        if item.selected.profile != profile or item.selected.schema != scope["schema"]:
            raise ValueError("mixed project profiles")
        previous, hints = None, {}
        if item.previous is not None:
            with reading("--reuse input"):
                previous = packet.envelope(item.previous)["report"]
                hints = packet.suggestions(previous, item.project, scope)
        priors.append(previous)
        inputs.append(_request(item, hints, share, intern))
    return inputs, priors


def _verify(ws: Workspace, items: list[Submission], scope: dict, inputs: list, priors: list):
    if not ws.offline:
        raise ValueError("project verification requires an installed toolchain")
    replies = ws.run_profile(scope["profile"], scope["schema"], inputs, project=True)
    results = []
    for item, request, previous, reply in zip(items, inputs, priors, replies, strict=True):
        report = finish(ws.review, item.selected, item.project, scope, request, reply)
        reused = [f"{name}.{label}" for name, labels in zip(item.project.order, reply["reused"], strict=True)
                  for label in labels]
        work = dict(kernel=reply["work"], recipes=reused)
        if previous is not None:
            work["changes"] = packet.changes(previous, report)
        results.append((report, work))
    return results


def run(ws: Workspace, items: list[Submission], *, share: bool = True,
        intern: bool = True) -> list[tuple[dict, dict]]:
    """Batch only the driver startup. Every graph has a separate kernel and store."""
    if not items:
        raise ValueError("project verification requires a selection")
    scope = packet.dependencies(ws.review, items[0].selected, upstream=ws.reader())
    return _verify(ws, items, scope, *_prepare(scope, items, share, intern))


@dataclass(slots=True)
class Capture:
    """One attempt, including partial identifiers on the launcher error path."""

    selected: Selection | None = None
    supplied: SourceCapture = field(default_factory=SourceCapture)
    project: Project | None = None
    incoming: bytes | None = None
    previous: bytes | None = None

    def read(self, args, review: Review) -> None:
        self.selected = Selection.read(Path(args.expect), review)
        audit = args.command == "audit-project"
        source = args.source if audit else args.inputs[0]
        if audit:
            path = args.inputs[0]
            with reading(f"project packet {ascii(path.name)}"):
                self.incoming = regular_bytes(path, packet.LIMIT, nofollow=True)
        if source is not None:
            self.project = self.supplied.read(source, self.selected)
        if args.reuse:
            with reading(f"previous project packet {ascii(args.reuse.name)}"):
                self.previous = regular_bytes(args.reuse, packet.LIMIT, nofollow=True)

    def hashes(self) -> dict:
        result = self.supplied.hashes()
        if self.selected is not None:
            result["selection_sha256"] = self.selected.identity
        if self.project is not None:
            result["project_sha256"] = self.project.identity
        if self.incoming is not None:
            result["bundle_sha256"] = digest(self.incoming)
        if self.previous is not None:
            result["reuse_sha256"] = digest(self.previous)
        return result


def execute(args, review: Review, capture: Capture, session=None) -> tuple[dict, dict, dict | None]:
    selected, incoming = capture.selected, capture.incoming
    if selected is None:
        raise ValueError("independent project selection required")
    if session is None and args.imports is not None and selected.profile != "address":
        raise ValueError("project --imports requires the address profile")
    if incoming is not None:
        with reading(f"audit input {ascii(args.inputs[0].name)}"):
            capture.project = packet.for_audit(incoming, review, selected, capture.project)
    project = capture.project
    if project is None:
        raise ValueError("project required")
    item = Submission(selected, project, capture.previous)
    build = None
    if session is None:
        with tempfile.TemporaryDirectory(prefix="entalith-project-") as tmp:
            ws = Workspace(review, Path(tmp), installed=installation(args.lean_prefix, review),
                           approved_imports=args.imports)
            # An independent auditor inlines the evidence in a new kernel for each module.
            (report, work), = run(ws, [item], share=incoming is None)
    else:
        if incoming is not None:
            raise ValueError("project audit requires a clean invocation")
        # Invalid candidate data is a command error. A damaged review or
        # build inside the trusted operation ends the session.
        try:
            scope = packet.dependencies(review, selected, upstream=installed_reader(session.approved_imports))
        except ImportsRequired:
            raise  # No import directory was configured for this session.
        except (ValueError, OSError, ReviewError):
            session.close()
            raise
        prepared = _prepare(scope, [item], True, True)
        with session.request() as ws:
            (report, work), = _verify(ws, [item], scope, *prepared)
            build = asdict(ws.build)
    if incoming is not None:
        if not report["approved"]:
            report.update(mode="audit-project", code=1, status="REJECTED", replay_code=report["code"])
        else:
            if packet.pack(selected, project, report) != incoming:
                raise ReviewError("project packet differs from the canonical fresh replay")
            report.update(mode="audit-project", status="AUDITED")
        report["bundle_sha256"] = digest(incoming)
    if args.bundle and report["approved"]:
        data = packet.pack(selected, project, report)
        with args.bundle.open("xb") as out:
            out.write(data)
        report["bundle_sha256"] = digest(data)
    return report, work, build
