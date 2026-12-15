"""Issue or independently audit one project under a fixed review."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import tempfile

import project_packet as packet
from project_files import Project, Selection
from project_report import finish, render as render
from replay import Review, ReviewError, Workspace, bounded_read, digest, installation


@dataclass(frozen=True, slots=True)
class Submission:
    selected: Selection
    project: Project
    previous: bytes | None = None


def _request(item: Submission, hints: dict, share: bool, intern: bool):
    roots = {r.module: dict(contractName=r.contract, raw=r.goal.raw.decode("ascii"))
             for r in item.selected.roots}
    files = [dict(moduleName=n, plan=src, exports=exports, root=roots.get(n), proposals=hints.get(n, []))
             for n, src, exports in zip(item.selected.order, item.project.sources,
                                        item.project.exports, strict=True)]
    return dict(files=files, share=share, intern=intern)


def _prepare(review: Review, items: list[Submission], share: bool, intern: bool):
    if not items:
        raise ValueError("project verification requires a selection")
    profile = items[0].selected.profile
    scope = packet.dependencies(review, items[0].selected)
    inputs, priors = [], []
    for item in items:
        if item.selected.profile != profile:
            raise ValueError("mixed project profiles")
        previous = packet.envelope(item.previous)["report"] if item.previous is not None else None
        hints = packet.suggestions(previous, item.selected, scope) if previous is not None else {}
        priors.append(previous)
        inputs.append(_request(item, hints, share, intern))
    return scope, inputs, priors


def _verify(ws: Workspace, items: list[Submission], scope: dict, inputs: list, priors: list):
    if not ws.offline:
        raise ValueError("project verification requires an installed toolchain")
    replies = ws.run_profile(scope["profile"], scope["schema"], inputs, project=True)
    results = []
    for item, request, previous, reply in zip(items, inputs, priors, replies, strict=True):
        report = finish(ws.review, item.selected, item.project, scope, request, reply)
        reused = [f"{name}.{label}" for name, labels in zip(item.selected.order, reply["reused"], strict=True)
                  for label in labels]
        work = dict(kernel=reply["work"], recipes=reused)
        if previous is not None:
            work["changes"] = packet.changes(previous, report)
        results.append((report, work))
    return results


def run(ws: Workspace, items: list[Submission], *, share: bool = True,
        intern: bool = True) -> list[tuple[dict, dict]]:
    """Batch only the driver startup. Every graph has a separate kernel and store."""
    return _verify(ws, items, *_prepare(ws.review, items, share, intern))


def execute(args, review: Review, session=None) -> tuple[dict, dict, dict | None]:
    selected = Selection.read(Path(args.expect))
    source = args.source if args.command == "audit-project" else args.inputs[0]
    project = Project.read(source, selected) if source is not None else None
    incoming = previous = None
    if args.command == "audit-project":
        incoming = bounded_read(args.inputs[0], "project packet", packet.LIMIT)
        project = packet.for_audit(incoming, review, selected, project)
    elif args.reuse:
        previous = bounded_read(args.reuse, "previous project", packet.LIMIT)
    if project is None:
        raise ValueError("project required")
    item = Submission(selected, project, previous)
    build = None
    if session is None:
        with tempfile.TemporaryDirectory(prefix="entalith-project-") as tmp:
            ws = Workspace(review, Path(tmp), installed=installation(args.lean_prefix, review))
            # An independent auditor inlines the evidence in a new kernel for each module.
            (report, work), = run(ws, [item], share=incoming is None)
    else:
        if incoming is not None:
            raise ValueError("project audit requires a clean invocation")
        # Invalid candidate data is a command error. A damaged review or
        # build inside the trusted operation ends the session.
        prepared = _prepare(review, [item], True, True)
        with session.request() as ws:
            (report, work), = _verify(ws, [item], *prepared)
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
