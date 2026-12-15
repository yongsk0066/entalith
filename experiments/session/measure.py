"""Paired pipeline measurements. Run with a new output path. See PROTOCOL.md."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
from time import perf_counter_ns as clock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import CLI, HERE, Review, canonical, digest, materialize, require
from evidence import pack, run
from native import Linked
from replay import Workspace, installation
from review_session import ReviewSession

ARMS = ("clean", "session", "linked", "groups", "mixed")
AUDITS = ("reader", "early")


def elapsed(start):
    return (clock() - start) // 1000


def baseline(home, edits, review):
    """Once, outside the stopwatch. All subsequent arms must reproduce these bytes."""
    with tempfile.TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        items = [edit.read(review) for edit in edits]
        reports = run(ws, items)
    cases = {}
    for edit, item, report in zip(edits, items, reports, strict=True):
        require(report["status"] == edit.status, edit.label)
        path = home / f"{edit.label}.vproof"
        case = dict(status=edit.status, report=digest(canonical(report)), inputs=report["inputs_sha256"])
        if report["approved"]:
            data = pack(item, report)
            path.write_bytes(data)
            case.update(packet=digest(data), size=len(data))
        cases[edit.label] = case
        (home / f"{edit.label}.json").write_bytes(canonical(report))
    return cases


def cli(args):
    p = subprocess.run([CLI, *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=420)
    require(p.returncode in range(4) and p.stdout, p.stderr[-500:])
    value = json.loads(p.stdout)
    reports = value if isinstance(value, list) else [value]
    codes = {r["code"] for r in reports}
    require(p.returncode == next(c for c in (3, 1, 2, 0) if c in codes), "exit status")
    return reports


class Trial:
    def __init__(self, arm, home, out, edits):
        self.arm, self.home, self.out, self.edits = arm, home, out, edits
        self.reference = {e.label: (home / f"{e.label}.json").read_bytes() for e in edits}
        self.packets = {e.label: (home / f"{e.label}.vproof").read_bytes()
                        for e in edits if e.status == "ACCEPTED"}
        self.finished = {}
        self.samples, self.modules = [], []
        self.prep = {}

    def record(self, edit, report, *, issue=False, audit=False, build=None):
        label = edit.label
        require(label not in self.finished, ("duplicate result", label))
        dest = self.out / f"{label}.vproof"
        if issue and label in self.packets:
            require(dest.read_bytes() == self.packets[label], ("packet", label))
        else:
            require(not dest.exists(), ("unexpected packet", label))
        if (issue or audit) and label in self.packets:
            require(report.pop("bundle_sha256") == digest(self.packets[label]), ("digest", label))
        if audit:
            require(report["status"] == "AUDITED" and report["mode"] == "audit", ("audit", label))
            report = dict(report, status="ACCEPTED", mode="verify")
        require(canonical(report) == self.reference[label], (self.arm, "report", label))
        self.finished[label] = report["status"]
        if build is not None:
            require(build["driver"] in ("language.Main", "language.ObservationMain"), "unexpected driver")
            self.modules.append([len(build["compiled"]), len(build["restored"])])

    def sample(self):
        self.samples.append(elapsed(self.start))

    def clean(self):
        for edit in self.edits:
            bundle = ["--bundle", self.out / f"{edit.label}.vproof"] if edit.mode == "verify" else []
            report, = cli([edit.mode, edit.source, *edit.options(), *bundle])
            self.record(edit, report, issue=True)
            self.sample()

    def session(self):
        with subprocess.Popen([CLI, "session", "--json"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as proc:
            for number, edit in enumerate(self.edits, 1):
                proc.stdin.write(edit.command(self.out / f"{edit.label}.vproof"))
                proc.stdin.flush()
                reply = json.loads(proc.stdout.readline())
                require(reply["sequence"] == number and reply["closed"] is False, "lost session")
                self.record(edit, reply["report"], issue=True, build=reply["build"])
                self.sample()
            proc.stdin.close()
            require(not proc.stdout.read() and proc.wait(timeout=10) == 1, "unexpected session exit")

    def linked(self):
        review = Review.load()
        driver = Linked(review, installation(None, review))
        self.prep = dict(us=elapsed(self.start), modules=len(driver._modules), bytes=len(driver.executable))
        try:
            for edit in self.edits:
                item = edit.read(review)
                report, build = driver.replay(item)
                if report["approved"]:
                    data = pack(item, report)
                    with (self.out / f"{edit.label}.vproof").open("xb") as dest:
                        dest.write(data)
                    report["bundle_sha256"] = digest(data)
                self.record(edit, report, issue=True, build=asdict(build))
                self.sample()
        finally:
            driver.close()

    def groups(self):
        groups = {}
        for edit in self.edits:
            groups.setdefault((edit.mode, edit.expect, edit.artifact), []).append(edit)
        for group in groups.values():
            first = group[0]
            reports = cli([first.mode, *(edit.source for edit in group), *first.options()])
            for edit, report in zip(group, reports, strict=True):
                self.record(edit, report)
            self.sample()

    def mixed(self):
        review = Review.load()
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(review, Path(tmp), installed=installation(None, review))
            reports = run(ws, [edit.read(review) for edit in self.edits])
            for edit, report in zip(self.edits, reports, strict=True):
                self.record(edit, report)
            self.sample()

    def audit(self):
        for edit in self.edits:
            if edit.label in AUDITS:
                path = self.home / f"{edit.label}.vproof"
                report, = cli(["audit", path, "--source", edit.source, *edit.options()])
                self.record(edit, report, audit=True)
                self.sample()

    def profile(self):
        # Additional diagnostic only. Time the actual session build up
        # to the first driver launch, with the same initial edit.
        edit = self.edits[0]
        review = Review.load()
        store = ReviewSession(review, installation(None, review))
        with store.request() as ws:
            launch = ws.invoke

            def timed(*args):
                self.prep["us"] = elapsed(self.start)
                return launch(*args)

            ws.invoke = timed
            report, = run(ws, [edit.read(review)])
        self.prep["modules"] = len(store._modules)
        self.prep["bytes"] = sum(map(len, store._modules.values()))
        self.record(edit, report)
        self.sample()
        store.close()

    def measure(self):
        self.start = clock()
        getattr(self, self.arm)()
        total = elapsed(self.start)
        required = (set(AUDITS) if self.arm == "audit" else {self.edits[0].label}
                    if self.arm == "profile" else set(self.reference))
        require(set(self.finished) == required, "missing cases")
        order = [e.label for e in self.edits if e.label in required]
        if self.arm != "groups":
            require(list(self.finished) == order, "unexpected reply order")
        require([self.finished[k] for k in order] ==
                [e.status for e in self.edits if e.label in required], "verdict/order")
        return dict(arm=self.arm, order=list(self.finished), cumulative_us=self.samples, total_us=total,
                    modules=self.modules, preparation=self.prep,
                    self_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    children_maxrss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def worker(arm, ref, reverse):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        edits = materialize(out / "inputs")
        if reverse:
            edits.reverse()
        print(json.dumps(Trial(arm, ref, out, edits).measure()))


def collect(output, rounds):
    review = Review.load()
    with tempfile.TemporaryDirectory() as tmp, output.open("x") as log:
        home = Path(tmp)
        edits = materialize(home / "inputs")
        cases = baseline(home, edits, review)
        lean = installation(None, review) / "bin/lean"
        header = dict(format="entalith.session-study/1", review=review.identity,
                      protocol=digest((HERE / "PROTOCOL.md").read_bytes()), lean=review.lock["lean_commit"],
                      os=platform.system(), version=platform.release(), arch=platform.machine(),
                      macos=platform.mac_ver()[0], compiler=subprocess.check_output(
                          [lean, "--version"], text=True).strip(),
                      python=platform.python_version(), cases=cases, rounds=rounds)
        print(json.dumps(header), file=log, flush=True)
        for i in range(rounds):
            index = i % len(ARMS)
            arms = ARMS[index:] + ARMS[:index]
            order = (("audit",) + arms if i % 2 else arms + ("audit",)) + ("profile",)
            for arm in order:
                require(Review.load() == review, "review changed")
                try:
                    child = subprocess.check_output([sys.executable, "-ISB", __file__, home,
                                                     "--arm", arm, *(["--reverse"] if i % 2 else [])],
                                                    timeout=2400)
                    row = json.loads(child)
                except BaseException:
                    print(json.dumps(dict(round=i+1, arm=arm, failed=True)), file=log, flush=True)
                    raise
                print(json.dumps(dict(round=i+1, **row)), file=log, flush=True)
                print(i+1, arm, round(row["total_us"] / 1e6, 3), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--arm", choices=(*ARMS, "audit", "profile"), help=argparse.SUPPRESS)
    p.add_argument("--reverse", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.arm:
        worker(args.arm, args.path, args.reverse)
    else:
        require(args.rounds > 0 and not args.reverse, "expected positive rounds")
        collect(args.path, args.rounds)
