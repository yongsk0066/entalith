"""Capture caller-selected bytes, run a fresh kernel and recheck the inputs before delivery."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace

import evidence
from goals import GOAL_LIMIT, Goal, canonical
import project_packet
from project_files import MANIFEST_LIMIT, SCOPE_FILE, Selection
import projects
from replay import ARTIFACT_LIMIT, PLAN_LIMIT, POLICY, Review, ReviewError, digest, regular_bytes
from preparation.store import Replay, require, stamp


def project_paths(args, discovered):
    """Resolve file names through the independently authorized scope first."""
    files = {args.expect: MANIFEST_LIMIT}
    source = args.source if args.audit else args.input
    selection = discovered.selected
    if not selection.scope.exact:
        files[args.expect.with_name(SCOPE_FILE)] = MANIFEST_LIMIT
    for root in selection.roots:
        files[args.expect.with_name(root.module + ".json")] = GOAL_LIMIT
    if source:
        files[source] = MANIFEST_LIMIT
        for name in discovered.project.order:
            files[source.with_name(name + ".ent")] = PLAN_LIMIT
    if args.reuse:
        files[args.reuse] = project_packet.LIMIT
    if args.audit:
        files[args.input] = project_packet.LIMIT
    return files


def frozen_project(args, review, source, body, supplied):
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
        return selection, supplied.read(manifest, selection)


def acquire(path, limit, kind=""):
    try:
        before = stamp(path)
        if not stat.S_ISREG(before[4]):
            raise ValueError(f"expected a regular {kind} file" if kind else "expected a regular input")
        if not before[4] & 0o444:
            raise ValueError("expected a readable regular input")
        raw = regular_bytes(path, limit, nofollow=True, kind=kind)
        require(stamp(path) == before, "input changed during acquisition")
        return path, before, raw
    except (FileNotFoundError, NotADirectoryError) as exc:
        if not kind:
            raise
        raise ValueError(f"expected a regular {kind} file") from exc


def capture(files):
    return tuple(acquire(path, limit) for path, limit in files.items())


@dataclass(frozen=True)
class SelectionKey:
    """Keep roles distinct even if the same files occur in a second request."""
    review: str
    audit: bool
    project: bool
    claim: str | None
    roles: tuple[tuple[str, Path], ...]
    destination: Path | None

    @classmethod
    def capture(cls, args, review):
        names = ("input", "expect", "previous_expect", "source", "reuse", "artifact")
        roles = tuple((role, getattr(args, role)) for role in names if getattr(args, role, None) is not None)
        return cls(review.identity, args.audit, args.project, getattr(args, "claim", None),
                   roles, args.bundle)


class Refusal(Exception):
    """A question or packet mismatch, distinct from an invalid local installation."""

    def __init__(self, report):
        self.report = report
        super().__init__(report["reason"])


@dataclass(frozen=True)
class Attempt:
    review: Review
    goal: Goal | None
    hashes: dict
    command: str

    def failure(self, error):
        code = 1 if isinstance(error, ReviewError) else 3
        return Refusal(evidence.refusal(self.review, self.goal, self.command, code,
                                        str(error), self.hashes))

    @contextmanager
    def submitted(self):
        try:
            yield
        except (OSError, ReviewError, ValueError) as error:
            raise self.failure(error) from error

    def destination(self, path):
        if path:
            with self.submitted():
                if os.path.lexists(path):
                    raise ValueError("bundle output already exists, supply a new path")
                if not path.parent.is_dir():
                    raise ValueError("bundle output directory does not exist")


def single(args, review, source):
    """Match goal selection and SuppliedFiles.read order without reopening an input by name."""
    limits, entries = {}, {}

    def take(path, limit, kind):
        if path not in entries:
            entries[path] = acquire(path, limit, kind)
            limits[path] = limit
        else:
            limits[path] = min(limits[path], limit)
        raw = entries[path][2]
        if len(raw) > limit:
            raise ValueError(f"{kind} exceeds {limit} bytes")
        return raw

    def question(path):
        return Goal.from_file(take(path, GOAL_LIMIT, "goal"))

    with Attempt(review, None, {}, args.command).submitted():
        goal = question(args.expect)
        if args.claim:
            goal = goal.assess(args.claim, question(args.previous_expect) if args.previous_expect else None)
    with Attempt(review, goal, {}, args.command).submitted():
        image = take(args.artifact, ARTIFACT_LIMIT, "artifact") if args.artifact else None
        packet = take(args.input, evidence.BUNDLE_LIMIT, "bundle") if args.audit else None
        plans = (take(source, PLAN_LIMIT, "plan"),) if source else ()
    return goal, evidence.SuppliedFiles(plans, image, packet), limits, tuple(entries.values())


def discover(args, review):
    """Authorize names with the ordinary reader, retaining its exact partial bindings."""
    inputs = projects.Capture()
    command = SimpleNamespace(command=args.command, inputs=(args.input,), source=args.source,
                              expect=args.expect, reuse=args.reuse)
    try:
        inputs.read(command, review)
    except (OSError, ReviewError, ValueError) as error:
        raise Attempt(review, None, inputs.hashes(), args.command).failure(error) from error
    return inputs


@dataclass(frozen=True)
class Request:
    item: evidence.Submission | projects.Submission
    packet: evidence.Packet | bytes | None
    files: dict
    snapshot: tuple
    selection: SelectionKey
    attempt: Attempt

    @classmethod
    def read(cls, args, review):
        selected = SelectionKey.capture(args, review)
        source = args.source if args.audit else args.input
        if args.project:
            discovered = discover(args, review)
            files = project_paths(args, discovered)
            snapshot = capture(files)
            body = {path: raw for path, _, raw in snapshot}
            incoming = body[args.input] if args.audit else None
            fileset = projects.Capture(incoming=incoming, previous=body.get(args.reuse))
            selection, project = frozen_project(args, review, source, body, fileset.supplied)
            fileset.selected, fileset.project = selection, project
            require(fileset == discovered, "project changed during acquisition")
            attempt = Attempt(review, None, fileset.hashes(), args.command)
            attempt.destination(args.bundle)
            if incoming is not None:
                with attempt.submitted(), projects.reading(f"audit input {ascii(args.input.name)}"):
                    project = project_packet.for_audit(incoming, review, selection, project)
                fileset.project = project
                attempt = Attempt(review, None, fileset.hashes(), args.command)
            item = projects.Submission(selection, project, fileset.previous)
        else:
            for path in (args.expect, args.previous_expect):
                if path is not None and not path.name.endswith(".json"):
                    raise ValueError("expected a goal .json file")
            if args.artifact is not None and args.claim:
                raise ValueError("select a change claim only on an observation")
            goal, fileset, files, snapshot = single(args, review, source)
            incoming, image = fileset.packet, fileset.artifact
            attempt = Attempt(review, goal, fileset.hashes(), args.command)
            attempt.destination(args.bundle)
            with attempt.submitted():
                text = fileset.sources[0].decode("ascii") if source else None
                if incoming is not None:
                    incoming = evidence.Packet.read(review, goal, incoming, source=text, artifact=image)
                    item = incoming.item
                else:
                    item = evidence.Submission(goal, text, image)
        result = cls(item, incoming, files, snapshot, selected, attempt)
        result.check(args, review)
        return result

    def check(self, args, review):
        # The selection, scope and manifest that determine the complete file
        # set are themselves in the snapshot. Never follow a changed manifest.
        reason = "request bytes, permissions or identity changed"
        try:
            require(SelectionKey.capture(args, review) == self.selection and
                    capture(self.files) == self.snapshot, reason)
        except (ValueError, OSError) as error:
            raise ReviewError(reason) from error

    @property
    def identity(self):
        goal = self.item.selected if isinstance(self.item, projects.Submission) else self.item.goal
        # Include mode, approval, goal and the bytes by role, never local paths.
        raw = {path: digest(data) for path, _, data in self.snapshot}
        key = self.selection
        return digest(canonical(dict(review=key.review, policy=POLICY, audit=key.audit,
                                     project=key.project, claim=key.claim, goal=goal.identity,
                                     roles={role: raw[path] for role, path in key.roles},
                                     issue=key.destination is not None, inputs=list(raw.values()))))

    def replay(self, workspace, issue):
        # Audits use the clean reference's independent, inline reconstruction.
        data = work = None
        if isinstance(self.item, projects.Submission):
            # Keep malformed submitted recipes distinct from a bad installation.
            scope = project_packet.dependencies(workspace.review, self.item.selected, upstream=workspace.reader())
            with self.attempt.submitted():
                prepared = projects._prepare(scope, [self.item], self.packet is None, True)
            (report, work), = projects._verify(workspace, [self.item], scope, *prepared)
            if self.packet is not None:
                if not report["approved"]:
                    report.update(mode="audit-project", status="REJECTED", replay_code=report["code"], code=1)
                else:
                    with self.attempt.submitted():
                        require(project_packet.pack(self.item.selected, self.item.project, report) == self.packet,
                                "project packet differs from the canonical fresh replay")
                    report.update(mode="audit-project", status="AUDITED")
                report["bundle_sha256"] = digest(self.packet)
            elif issue and report["approved"]:
                data = project_packet.pack(self.item.selected, self.item.project, report)
        else:
            # Separate submission failures from installation or replay failures.
            # Bind the same captured goal, image, claim and source even on refusal.
            with self.attempt.submitted():
                self.item.request(workspace.review)
            report, = evidence.run(workspace, [self.item])
            if self.packet is not None:
                with self.attempt.submitted():
                    report = self.packet.compare(report)
                if self.item.artifact is not None and "artifact" not in dict(self.selection.roles):
                    report["artifact_origin"] = "embedded"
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
