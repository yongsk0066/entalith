"""Paired project edit trials. All paths include a new issuing or auditing build."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
from time import perf_counter_ns as clock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import HERE, ROOT, Project, Selection, canonical, cases
from matrix import Review, Submission, build, digest, installation, packet, require, run
from review_session import ReviewSession

CLI = ROOT / "bin/entalith"
PUBLIC = ("fresh", "session", "previous")
INTERNAL = ("inline", "declarations", "terms")
BATCH = tuple("batch-" + name for name in INTERNAL)
ARMS = (*PUBLIC, *INTERNAL, *BATCH, "recipient")
ORDER = ("original", "format", "alarm", "stale", "replace", "advance", "restore")
SCHEMA = "entalith.project-study/1"


def rotation(i):
    # Advance three positions at a time. Each arm changes predecessor on
    # alternating rounds when the traversal direction reverses.
    j = (3 * i) % len(ARMS)
    order = ARMS[j:] + ARMS[:j]
    return tuple(reversed(order)) if i % 2 else order


def elapsed(start):
    return (clock() - start) // 1000


@dataclass(frozen=True)
class Edit:
    label: str
    source: Path
    expect: Path

    def read(self):
        roots = Selection.read(self.expect)
        return Submission(roots, Project.read(self.source, roots))


def materialize(home):
    tests = {c.label: c for c in cases()}
    base = tests["original"]
    b, *rest = base.project.sources
    formatted = b.replace("  ", "\t").replace("\n", "\r\n")
    tests["format"] = replace(base, project=replace(base.project, sources=(formatted, *rest)))
    tests["restore"] = base
    for label in ORDER:
        c = tests[label]
        out = home / label
        out.mkdir(parents=True)
        (out / "project.json").write_bytes(c.project.manifest)
        for name, text in zip(c.selected.order, c.project.sources, strict=True):
            (out / f"{name}.ent").write_bytes(text.encode("ascii"))
        roots = c.selected.description()
        for item in roots["roots"]:
            (out / f"{item['module']}.json").write_bytes(canonical(item.pop("goal")))
        (out / "roots.json").write_bytes(canonical(roots))
        yield Edit(label, out / "project.json", out / "roots.json")


def baseline(folder):
    """Independent per-file replay without previous proposals, outside the timer."""
    edits = list(materialize(folder / "reference"))
    items = [e.read() for e in edits]
    with build() as ws:
        results = run(ws, items, share=False)
    identities = {}
    for e, item, (report, _) in zip(edits, items, results, strict=True):
        require(report["code"] == int(e.label == "stale"), e.label)
        body = canonical(report)
        (folder / f"{e.label}.json").write_bytes(body)
        identities[e.label] = dict(report=digest(body), code=report["code"],
            selection=item.selected.identity, project=item.project.identity)
        if report["approved"]:
            data = packet.pack(item.selected, item.project, report)
            (folder / f"{e.label}.vproof").write_bytes(data)
            identities[e.label].update(packet=digest(data), size=len(data))
    return identities


def cli(*args):
    p = subprocess.run([CLI, *args, "--json"], capture_output=True, stdin=subprocess.DEVNULL, timeout=420)
    require(p.stdout and p.returncode in (0, 1), p.stderr[-500:])
    report = json.loads(p.stdout)
    require(report["code"] == p.returncode, "exit status")
    return report, report.pop("work")


class Trial:
    def __init__(self, arm, home, out):
        self.arm, self.home, self.out = arm, home, out
        self.edits = list(materialize(out / "files"))
        self.reference = {e.label: (home / f"{e.label}.json").read_bytes() for e in self.edits}
        self.packets = {e.label: (home / f"{e.label}.vproof").read_bytes()
                        for e in self.edits if e.label != "stale"}
        self.ticks, self.trace, self.preparation = [], [], []

    def dest(self, edit):
        return self.out / f"{edit.label}.vproof"

    def record(self, edit, report, work, modules=None):
        name = edit.label
        if name in self.packets:
            data = self.packets[name]
            require(report.pop("bundle_sha256") == digest(data), ("digest", name))
            if self.arm == "recipient":
                require(report["status"] == "AUDITED" and report["mode"] == "audit-project", name)
                report.update(status="ACCEPTED", mode="project")
            else:
                require(self.dest(edit).read_bytes() == data, ("packet", name))
        else:
            require(not self.dest(edit).exists(), "issued for an unproved root")
        require(canonical(report) == self.reference[name], ("report", self.arm, name))
        if self.arm != "previous" or name == "original":
            require("changes" not in work and not work["recipes"], "unexpected lookup")
        self.trace.append(dict(edit=name, kernel=work["kernel"], recipes=work["recipes"], modules=modules))
        self.ticks.append(elapsed(self.start))

    def public(self):
        if self.arm == "recipient":
            e = self.edits[0]
            reply = cli("audit-project", self.home / "original.vproof", "--source", e.source, "--expect", e.expect)
            self.record(e, *reply)
        elif self.arm == "fresh":
            for e in self.edits:
                reply = cli("project", e.source, "--expect", e.expect, "--bundle", self.dest(e))
                self.record(e, *reply)
        else:
            with subprocess.Popen([CLI, "session", "--json"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
                for number, e in enumerate(self.edits, 1):
                    cmd = dict(project=str(e.source), expect=str(e.expect), bundle=str(self.dest(e)))
                    if number > 1 and self.arm == "previous":
                        cmd["reuse"] = str(self.dest(self.edits[0]))
                    p.stdin.write(canonical(cmd) + b"\n")
                    p.stdin.flush()
                    reply = json.loads(p.stdout.readline())
                    require(reply["sequence"] == number and reply["closed"] is False, e.label)
                    meta = reply["build"]
                    self.record(e, reply["report"], reply["work"], [len(meta["compiled"]), len(meta["restored"])])
                p.stdin.close()
                require(not p.stdout.read() and p.wait(timeout=10) == 1, "session exit")

    def control(self, ws, edits):
        began = clock()
        invoke = ws.invoke

        def timed(*args):
            self.preparation.append(elapsed(began))
            return invoke(*args)

        ws.invoke = timed
        items = [e.read() for e in edits]
        kind = self.arm.removeprefix("batch-")
        answers = run(ws, items, share=kind != "inline", intern=kind == "terms")
        for e, item, (report, work) in zip(edits, items, answers, strict=True):
            if report["approved"]:
                data = packet.pack(item.selected, item.project, report)
                with self.dest(e).open("xb") as output:
                    output.write(data)
                report["bundle_sha256"] = digest(data)
            self.record(e, report, work)

    def measure(self):
        self.start = clock()
        if self.arm in INTERNAL:
            review = Review.load()
            session = ReviewSession(review, installation(None, review))
            try:
                for e in self.edits:
                    with session.request() as ws:
                        self.control(ws, [e])
            finally:
                session.close()
        elif self.arm in BATCH:
            with build() as ws:
                self.control(ws, self.edits)
        else:
            self.public()
        total = elapsed(self.start)
        return dict(arm=self.arm, cumulative_us=self.ticks, total_us=total, preparation_us=self.preparation,
                    trace=self.trace, self_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    children_maxrss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def collect(path, rounds):
    review = Review.load()
    with tempfile.TemporaryDirectory() as tmp, path.open("x") as f:
        folder = Path(tmp)
        manifest = baseline(folder)
        meta = dict(format=SCHEMA, review=review.identity, lean=review.lock["lean_commit"],
                    protocol=digest((HERE / "PROTOCOL.md").read_bytes()), rounds=rounds,
                    os=platform.system(), version=platform.release(), arch=platform.machine(),
                    macos=platform.mac_ver()[0], python=platform.python_version(), cases=manifest)
        print(json.dumps(meta), file=f, flush=True)
        for i in range(rounds):
            for arm in rotation(i):
                require(Review.load() == review, "review changed")
                try:
                    child = subprocess.check_output([sys.executable, "-ISB", __file__, folder, "--arm", arm],
                                                    timeout=1800)
                    row = dict(json.loads(child), round=i + 1)
                    print(json.dumps(row), file=f, flush=True)
                    print(i+1, arm, row["total_us"] / 1e6, flush=True)
                except Exception as problem:
                    print(json.dumps(dict(round=i+1, arm=arm, failed=type(problem).__name__)), file=f, flush=True)
                    raise
        require(Review.load() == review, "review changed after last trial")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rounds", type=int, choices=(1, 5), default=5)
    parser.add_argument("--arm", choices=ARMS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.arm:
        with tempfile.TemporaryDirectory() as work:
            print(json.dumps(Trial(args.arm, args.output, Path(work)).measure()))
    else:
        collect(args.output, args.rounds)
