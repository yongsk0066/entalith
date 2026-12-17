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
from typing import NamedTuple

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


def inventory():
    return digest((ROOT / "review/preparation.sha256").read_bytes())


def check_header(header, selected=None):
    require(header["review"] == REFERENCE and header["study"] == digest((HERE / "PREPARATION.md").read_bytes()),
            "series design changed")
    fields = {"format", "review", "study", "arch", "os", "python"}
    if header["format"] == "entalith.preparation/1":
        require(set(header) == fields and selected is None, "earlier clocks have no launcher inventory")
    else:
        pin = inventory() if selected is None else selected
        require(header["format"] == "entalith.preparation/2" and set(header) == fields | {"host"}
                and fingerprint(pin) and header["host"] == pin, "different preparation inventory")


def collect(path):
    review = Review.load()
    require(review.identity == REFERENCE, "review changed")
    host = inventory()
    with path.open("xb") as log:
        append(log, dict(format="entalith.preparation/2", host=host, os=platform.system(), arch=platform.machine(),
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
                    require(host == inventory(), "preparation inventory changed during run")
                for root, _, _ in os.walk(temp):
                    Path(root).chmod(0o700)


def signature(events):
    return [{k: v for k, v in row["details"].items() if k != "stderr"} for row in events]


def bound_stages(stats, elapsed, *, event=None):
    """Check the internal clock against the outer phase and the emitted timing stream."""
    fields = ["acquire_ns", "environment_ns"]
    if event is None:
        fields.append("prepare_ns")
    else:
        fields.extend(("installation_ns", "replay_and_validation_ns"))
        raw = (json.dumps(stats, sort_keys=True) + "\n").encode("ascii")
        require(digest(raw) == event["details"]["stderr"], "stage report differs from this attempt")
    require({k for k in stats if k.endswith("_ns")} == {*fields, "total_ns"} and
            type(elapsed) is int and type(stats["total_ns"]) is int and
            0 < stats["total_ns"] <= elapsed and
            all(type(stats[k]) is int and stats[k] >= 0 for k in fields) and
            sum(stats[k] for k in fields) <= stats["total_ns"], "invalid stage timing")
    return {k: stats[k] for k in fields}


def score(path, *, selected=None):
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
    check_header(header, selected)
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
                        data["phases"]["command"] == "prepare" and data["modules"] == 31, "wrong setup")
                bound_stages(data["phases"], data["total"])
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
                        and stats["restored"] == (31 if route == "C" else 25), "setup binding")
                if route == "C":
                    require(stats["command"] == ("audit" if name == "receive" else "verify")
                            and fingerprint(stats["request_sha256"]), "wrong prepared operation")
                attempt, = (e for e in row["entries"] if e["operation"] == name)
                for field, ns in bound_stages(stats, phases[name], event=attempt).items():
                    components[route, field] += ns
    require(not rows and len(verified) == 12, "incomplete comparison")
    return setup_cost, elapsed, components


def parts(path, setup_cost, elapsed):
    """Partition the four paid edits exactly once. Report overlapping subintervals separately."""
    totals, intervals = defaultdict(int), defaultdict(int)
    for raw in path.read_bytes().splitlines():
        row = json.loads(raw)
        if "entries" not in row or row["task"][2] == "base":
            continue
        route, entries = row["route"], row["entries"]
        role_cost = defaultdict(int)
        last = 0
        for e in entries:
            role_cost[e["role"]] += e["end"] - e["start"]
            role_cost["between"] += e["start"] - last
            last = e["end"]
        domain, _, change = row["task"]
        require(sum(role_cost.values()) == elapsed[row["round"], route, domain, change], "role clocks")
        for key, amount in role_cost.items():
            totals[route, key] += amount
        events = {e["operation"]: e for e in entries}
        intervals[route, "stale"] += events["stale"]["end"] - events["stale"]["start"]
        intervals[route, "until_check"] += events["issue"]["start"] - events["stale"]["end"]
        for timing in row["timing"].values():
            stats = timing["stats"]
            for name in ("acquire_ns", "environment_ns", "installation_ns", "replay_and_validation_ns"):
                intervals[route, name] += stats[name]
    for route in TOOLS:
        totals[route, "setup"] = sum(setup_cost.get((r, route), 0) for r in range(4))
    return totals, intervals


class RoundCosts(NamedTuple):
    setup: int
    clean: int
    prepared: int
    savings: list[int]
    with_bases: list[int]


def round_costs(setup_cost, elapsed, number, fresh, prepared):
    setup = setup_cost[number, prepared]
    clean, restored = 0, setup
    bases = sum(elapsed[number, fresh, d, c]-elapsed[number, prepared, d, c] for d, c in TASKS[:2])
    net = []
    for d, c in TASKS[2:]:
        clean += elapsed[number, fresh, d, c]
        restored += elapsed[number, prepared, d, c]
        net.append(clean - restored)
    return RoundCosts(setup, clean, restored, net, [v + bases for v in net])


def tables(setup_cost, elapsed, *, prefixes=False):
    from timing_tables import seconds, table
    rounds = {tool: [round_costs(setup_cost, elapsed, i, *arms) for i in range(4)]
              for tool, arms in (("Entalith", "AC"), ("Lean", "BD"))}
    if prefixes:
        labels = "Tool | Round | Setup | Clean total | Prepared total | After 1 | After 2 | After 3 | After 4"
        rows = ((tool, i, *map(seconds, [r.setup, r.clean, r.prepared, *r.savings]))
                for tool, runs in rounds.items() for i, r in enumerate(runs, 1))
        yield table(labels, rows)
    else:
        labels = "Round | Clean Entalith | Prepared Entalith | Saving | Clean Lean | Prepared Lean | Saving | Difference"
        rows = []
        for i, (a, b) in enumerate(zip(rounds["Entalith"], rounds["Lean"], strict=True), 1):
            totals = [value for r in (a, b) for value in (r.clean, r.prepared, r.savings[-1])]
            rows.append((i, *map(seconds, totals), seconds(a.prepared - b.prepared, signed=True)))
        yield table(labels, rows, label=None)
    first = "Task" if prefixes else "Mean seconds per edit, before setup"
    names = ("Join base", "Literal base", "Join repair", "Literal loss", "Join loss", "Literal repair")
    rows = []
    for name, (domain, case) in zip(names, TASKS, strict=True):
        if prefixes or case != "base":
            rows.append((name, *(seconds(sum(elapsed[r, route, domain, case] for r in range(4))/4)
                                 for route in "ACBD")))
    yield table(first + " | Clean Entalith | Prepared Entalith | Clean Lean | Prepared Lean", rows)


def describe(path, *, selected=None, check=False):
    setup_cost, elapsed, components = score(path, selected=selected)
    if check:
        import timing_tables
        printed = tables(setup_cost, elapsed, prefixes=path.name == "matched.jsonl")
        timing_tables.check(HERE / "RESULTS.md", path, *printed)

    def sec(t):
        return round(t/1e9, 3)
    print("Tool, round, preparation, clean edits, prepared edits, savings after each edit (s), with bases")
    for fresh, prepared in ("AC", "BD"):
        for number in range(4):
            costs = round_costs(setup_cost, elapsed, number, fresh, prepared)
            print(TOOLS[fresh], number, sec(costs.setup), sec(costs.clean), sec(costs.prepared),
                  list(map(sec, costs.savings)), list(map(sec, costs.with_bases)))
        for d, c in TASKS:
            print(TOOLS[fresh], d, c, *[sec(sum(elapsed[r, route, d, c] for r in range(4))/4)
                                       for route in (fresh, prepared)])
    print("All prepared commands, including bases", {key: sec(value) for key, value in components.items()})
    print("Prepared Entalith minus prepared Lean by round, including both setups, excluding bases (s)")
    for r in range(4):
        edits = [elapsed[r, "C", d, c] - elapsed[r, "D", d, c] for d, c in TASKS[2:]]
        build = setup_cost[r, "C"] - setup_cost[r, "D"]
        print(r + 1, sec(build), list(map(sec, edits)), sec(build + sum(edits)))
    total, costs = parts(path, setup_cost, elapsed)
    for title, data in (("Partition", total), ("Subintervals", costs)):
        print(title, "mean over four rounds of four edits without bases (s)")
        for route in TOOLS:
            print(route, {key: sec(v / 4) for (arm, key), v in data.items() if arm == route})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--inventory", help="independent SHA-256 of the preparation inventory at measurement")
    parser.add_argument("--check", action="store_true", help="compare both published tables for this recording")
    args = parser.parse_args()
    if args.check and args.collect:
        parser.error("check a published recording separately from collection")
    if args.collect:
        collect(args.record)
    describe(args.record, selected=args.inventory, check=args.check)
