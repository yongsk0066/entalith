"""Matched controls through independent receipt. See PREPARATION.md for the design."""
from __future__ import annotations

from collections import defaultdict
from io import StringIO
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import (ROOT, REFERENCE, Review, Goal, canonical, digest, proof, require,
                     trial, validate_attempt)
from receipts import fingerprint, score as reference, validate

ORDERS = ("ABDC", "BCAD", "CDBA", "DACB")
TASKS = (("join", "base"), ("registry", "base"), ("join", "one"),
         ("registry", "two"), ("join", "two"), ("registry", "one"))
TOOLS = {"A": "ent", "B": "lean", "C": "ent", "D": "lean"}
EXE = ROOT / "bin/entalith-prepared"


def schedule(round_id):
    for i, (domain, case) in enumerate(TASKS):
        for route in ORDERS[(round_id + i) % len(ORDERS)]:
            yield route, (domain, TOOLS[route], case)


def setup(home, route, label):
    build = home / (route + "-" + label)
    args = ["--build", build, "--review", REFERENCE, "--profiles", "observation"]
    start = monotonic_ns()
    call = subprocess.run([EXE, "prepare", *args, "--timing"], check=True, capture_output=True, timeout=300)
    elapsed = monotonic_ns() - start
    result = json.loads(call.stdout)
    require(result["status"] == "PREPARED" and not result["approved"], "installation")
    pin = result["pin"]
    cost = dict(role=label, route=route, total=elapsed, modules=result["modules"],
                pin=pin, phases=json.loads(call.stderr))
    return cost, (build, pin)


def harness(installs, route, timings):
    if route in "AB":
        return proof

    def prepared(folder, domain, case, arm, src, question, review, phase):
        goal = Goal.from_file(question.read_bytes())
        source = src.read_bytes()
        packet = folder / "evidence.vproof"
        audit = phase == "receive"
        setup, pin = installs[route, "reader" if audit else "author"]
        if arm == "lean":
            command = [sys.executable, "-ISB", HERE / "direct_prepared.py", src]
        else:
            command = ([EXE, "audit", packet, "--source", src] if audit else [EXE, "verify", src])
            command.extend(["--profiles", "observation", "--timing"])
            if phase == "issue":
                command.extend(["--bundle", packet])
        call = subprocess.run([*command, "--expect", question, "--pin", pin, "--build", setup,
                               "--review", review.identity], cwd=folder, capture_output=True, timeout=300)
        require(src.read_bytes() == source and question.read_bytes() == goal.raw, "inputs changed")
        if not call.stdout:
            raise RuntimeError(call.stderr.decode()[-640:])
        details = validate_attempt(domain, case, arm, source, goal, review, call.returncode, call.stdout,
                                   stale=phase == "stale", audit=audit)
        timings[phase] = dict(pin=pin, stats=json.loads(call.stderr))
        return dict(details, stderr=digest(call.stderr))

    return prepared


def append(log, value):
    row = dict(value, id=digest(canonical(value)))
    log.write(canonical(row)+b"\n")
    log.flush()


def collect(path):
    review = Review.load()
    require(review.identity == REFERENCE, "review changed")
    with path.open("xb") as log:
        append(log, dict(format="entalith.preparation/1", os=platform.system(), arch=platform.machine(),
                         python=platform.python_version(), review=review.identity,
                         study=digest((HERE / "PREPARATION.md").read_bytes())))
        for number in range(4):
            with TemporaryDirectory() as temp:
                installs = {}
                for route in ("CD" if number % 2 == 0 else "DC"):
                    for label in ("author", "reader"):
                        cost, installs[route, label] = setup(Path(temp), route, label)
                        append(log, dict(round=number, setup=cost))
                for route, task in schedule(number):
                    print(number, route, *task, flush=True)
                    record, timing = StringIO(), {}
                    with TemporaryDirectory() as work:
                        try:
                            trial(Path(work), *task, review, record, check_proof=harness(installs, route, timing))
                        finally:
                            entries = [json.loads(line) for line in record.getvalue().splitlines()]
                            append(log, dict(round=number, route=route, task=task, timing=timing, entries=entries))
                    validate(task, entries)
                for root, dirs, files in os.walk(temp):
                    Path(root).chmod(0o700)


def signature(events):
    return [{k: v for k, v in row["details"].items() if k != "stderr"} for row in events]


def score(path):
    known = (HERE / "reference.jsonl").read_bytes().splitlines()
    reference(known)
    comparisons = defaultdict(list)
    for entry in map(json.loads, known[1:]):
        comparisons[tuple(entry["task"])].append(entry)
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(len(rows) == 113, "expected a header, 16 installations and 96 handoffs")
    for row in rows:
        require(row.pop("id") == digest(canonical(row)), "trial digest")
    header, *rows = rows
    require(header["format"] == "entalith.preparation/1" and header["review"] == REFERENCE and
            header["study"] == digest((HERE / "PREPARATION.md").read_bytes()), "series design changed")
    setup_cost, elapsed, verified = defaultdict(int), {}, {}
    pins = set()
    components = defaultdict(int)
    for r in range(4):
        builds = {}
        for route in ("CD" if r % 2 == 0 else "DC"):
            for label in ("author", "reader"):
                first = rows.pop(0)
                data = first["setup"]
                require(first["round"] == r and data["role"] == label and data["route"] == route and
                        fingerprint(data["pin"]) and data["pin"] not in pins and
                        data["total"] >= data["phases"]["total_ns"] > 0 and
                        data["phases"]["command"] == "prepare" and data["modules"] == 31, "wrong setup")
                pins.add(data["pin"])
                builds[route, label] = data["pin"]
                setup_cost[r, route] += data["total"]
        for route, task in schedule(r):
            row = rows.pop(0)
            require(row["route"] == route and tuple(row["task"]) == task and row["round"] == r and
                    all(tuple(event["task"]) == task for event in row["entries"]), "order changed")
            phases = validate(task, row["entries"])
            domain, tool, case = task
            elapsed[r, route, domain, case] = phases["total"]
            sig = signature(row["entries"])
            require(verified.setdefault(task, sig) == sig == signature(comparisons[task]),
                    "different response or evidence within a tool")
            expected = {"stale"} if case != "base" else set()
            if case != "two":
                expected.update(("issue", "receive"))
            require(set(row["timing"]) == (expected if route in "CD" else set()), "missing phases")
            for name, timing in row["timing"].items():
                stats = timing["stats"]
                require(timing["pin"] == builds[route, "reader" if name == "receive" else "author"]
                        and stats["restored"] == (31 if route == "C" else 25)
                        and 0 < stats["total_ns"] <= phases[name], "setup binding")
                if route == "C":
                    require(stats["command"] == ("audit" if name == "receive" else "verify")
                            and fingerprint(stats["request_sha256"]), "wrong prepared operation")
                spent = 0
                for field in ("acquire_ns", "environment_ns", "installation_ns", "replay_and_validation_ns"):
                    require(type(stats[field]) is int and stats[field] >= 0, "invalid timing")
                    components[route, field] += stats[field]
                    spent += stats[field]
                require(spent <= stats["total_ns"], "unaccounted stage time")
    require(not rows and len(verified) == 12, "incomplete comparison")
    return setup_cost, elapsed, components


def describe(path):
    setup_cost, elapsed, components = score(path)
    def sec(t):
        return round(t/1e9, 3)
    print("Tool, round, preparation, clean edits, prepared edits, savings after each edit (s), with bases")
    for fresh, prepared in ("AC", "BD"):
        for number in range(4):
            setup = setup_cost[number, prepared]
            totals = {fresh: 0, prepared: setup}
            bases = sum(elapsed[number, fresh, d, c]-elapsed[number, prepared, d, c] for d, c in TASKS[:2])
            net = []
            for d, c in TASKS[2:]:
                for route in (fresh, prepared):
                    totals[route] += elapsed[number, route, d, c]
                net.append(totals[fresh]-totals[prepared])
            print(TOOLS[fresh], number, sec(setup), *map(sec, totals.values()), list(map(sec, net)),
                  list(map(lambda v: sec(v+bases), net)))
        for d, c in TASKS:
            print(TOOLS[fresh], d, c, *[sec(sum(elapsed[r, route, d, c] for r in range(4))/4)
                                       for route in (fresh, prepared)])
    print({key: sec(value) for key, value in components.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    if args.collect:
        collect(args.record)
    describe(args.record)
