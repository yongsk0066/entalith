"""Capture caller-selected bytes, run a fresh kernel and recheck the inputs before delivery."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import stat
import tempfile

import evidence
from goals import GOAL_LIMIT, OBSERVATION, Goal, canonical
import project_packet
from project_files import MANIFEST_LIMIT, SCOPE_FILE, Project, Selection
import projects
from replay import PLAN_LIMIT, ReviewError, digest, regular_bytes
from preparation.store import Replay, require, stamp


def read(path, limit):
    return regular_bytes(path, limit, nofollow=True)


def paths(args, review):
    """Resolve file names through the independently authorized scope first."""
    files = {args.expect: GOAL_LIMIT}
    source = args.source if args.audit else args.input
    if args.project:
        selection = Selection.read(args.expect, review)
        files[args.expect] = MANIFEST_LIMIT
        if not selection.scope.exact:
            files[args.expect.with_name(SCOPE_FILE)] = MANIFEST_LIMIT
        for root in selection.roots:
            files[args.expect.with_name(root.module + ".json")] = GOAL_LIMIT
        if source:
            files[source] = MANIFEST_LIMIT
            order, _ = Project._manifest(read(source, MANIFEST_LIMIT), selection)
            for name in order:
                files[source.with_name(name + ".ent")] = PLAN_LIMIT
        if args.reuse:
            files[args.reuse] = project_packet.LIMIT
    else:
        if source:
            files[source] = PLAN_LIMIT
        if args.previous_expect:
            files[args.previous_expect] = GOAL_LIMIT
    if args.audit:
        files[args.input] = project_packet.LIMIT if args.project else evidence.BUNDLE_LIMIT
    return files


def frozen_project(args, review, source, body):
    """Resolve both namespaces using only the captured leaf bytes.

    Keep the selecting files apart from the submitted project even when
    a project has a module with the same base name as a root question.
    """
    with tempfile.TemporaryDirectory(prefix="entalith-inputs-") as tmp:
        location = Path(tmp)
        def stage(name, path, suffix):
            folder = location / name
            folder.mkdir(mode=0o700)
            for target, raw in body.items():
                if target == path or (target.parent == path.parent and target.suffix == suffix):
                    with (folder / target.name).open("xb") as out:
                        out.write(raw)
            return folder / path.name

        goal = stage("questions", args.expect, ".json")
        selection = Selection.read(goal, review)
        if not source:
            return selection, None
        manifest = stage("source", source, ".ent")
        return selection, Project.read(manifest, selection)


def capture(files):
    entries = []
    for path, limit in files.items():
        before = stamp(path)
        require(stat.S_ISREG(before[4]) and before[4] & 0o444, "expected a readable regular input")
        raw = read(path, limit)
        require(stamp(path) == before, "input changed during acquisition")
        entries.append((path, before, raw))
    return tuple(entries)


@dataclass(frozen=True)
class Request:
    item: evidence.Submission | projects.Submission
    packet: evidence.Packet | bytes | None
    files: dict
    snapshot: tuple

    @classmethod
    def read(cls, args, review):
        files = paths(args, review)
        snapshot = capture(files)
        body = {path: raw for path, _, raw in snapshot}
        incoming = body[args.input] if args.audit else None
        source = args.source if args.audit else args.input
        if args.project:
            selection, project = frozen_project(args, review, source, body)
            if incoming is not None:
                project = project_packet.for_audit(incoming, review, selection, project)
            item = projects.Submission(selection, project, body.get(args.reuse))
        else:
            goal = Goal.from_file(body[args.expect], schema=OBSERVATION)
            if args.claim:
                earlier = Goal.from_file(body[args.previous_expect], schema=OBSERVATION) if args.previous_expect else None
                goal = goal.assess(args.claim, earlier)
            text = body[source].decode("ascii") if source else None
            if incoming is not None:
                incoming = evidence.Packet.read(review, goal, incoming, source=text)
                item = incoming.item
            else:
                item = evidence.Submission(goal, text)
        result = cls(item, incoming, files, snapshot)
        result.check(args, review)
        return result

    def check(self, args, review):
        if paths(args, review) != self.files or capture(self.files) != self.snapshot:
            raise ReviewError("request bytes, permissions or identity changed")

    @property
    def identity(self):
        return digest(canonical([digest(raw) for _, _, raw in self.snapshot]))

    def replay(self, workspace, issue):
        # Audits use the clean reference's independent, inline reconstruction.
        data = work = None
        if isinstance(self.item, projects.Submission):
            (report, work), = projects.run(workspace, [self.item], share=self.packet is None)
            if self.packet is not None:
                if not report["approved"]:
                    report.update(mode="audit-project", status="REJECTED", replay_code=report["code"], code=1)
                else:
                    require(project_packet.pack(self.item.selected, self.item.project, report) == self.packet,
                            "project packet differs from the canonical fresh replay")
                    report.update(mode="audit-project", status="AUDITED")
                report["bundle_sha256"] = digest(self.packet)
            elif issue and report["approved"]:
                data = project_packet.pack(self.item.selected, self.item.project, report)
        else:
            report, = evidence.run(workspace, [self.item])
            if self.packet is not None:
                report = self.packet.compare(report)
            elif issue and report["approved"]:
                data = evidence.pack(self.item, report)
        if data is not None:
            report["bundle_sha256"] = digest(data)
        return report, work, data

    def execute(self, args, installed):
        with tempfile.TemporaryDirectory(prefix="entalith-fresh-") as folder:
            workspace = Replay(installed, Path(folder))
            report, work, data = self.replay(workspace, args.bundle is not None)
        installed.check()
        self.check(args, installed.context.review)
        if data is not None:
            with args.bundle.open("xb") as handle:
                handle.write(data)
        return report, work, workspace.count
