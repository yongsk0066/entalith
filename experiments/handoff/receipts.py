"""Validate recorded events against public inputs and print measured intervals."""
from collections import defaultdict
from datetime import datetime
import argparse
from itertools import groupby, pairwise
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import (APP, PILOT, REFERENCE, Goal, POLICY, canonical, check_capture, controls, decode,
                     diagnose, digest, expected, order, require, solution)
from records import read


def historical():
    # The historical attempts include measured floating point durations.
    import json
    data = json.loads((PILOT / "trials.json").read_bytes())
    items = data["trials"]
    require(len(items) == 48 and data["review"] == REFERENCE, "different pilot")
    records = {(r["label"], r["step"], r["arm"]): r for r in items}
    attempts = [c for r in items for role in ("author", "recipient") for c in r[role]["attempts"]]
    require(len(records) == 48 and len(attempts) == 244, "duplicate task or missing attempt")

    def ms(value):
        return round(datetime.fromisoformat(value).timestamp()*1000)

    def durations(row):
        a = row["author"]["attempts"]
        require(a[1]["mode"] == "stale" and a[1]["code"] == 1 and a[1]["binding_checked"]
                and a[1]["source"] == records[row["label"], "base", row["arm"]]["source"]
                and a[-1]["mode"] in ("proof", "pair")
                and all(c["mode"] in ("preview", "apply") for c in a[2:-1])
                and all(ms(x["end"]) <= ms(y["start"]) for x, y in pairwise(a)), "unexpected sequence")
        commands = sum(ms(c["end"])-ms(c["start"]) for c in a[2:-1])
        return (ms(row["end"])-ms(row["released"]), ms(row["submitted"])-ms(row["released"]),
                ms(a[-1]["start"])-ms(a[1]["end"])-commands)

    parts = []
    for label, case, arm in records:
        if case == "base" or arm != "GE":
            continue
        ent, lean = (durations(records[label, case, key]) for key in ("GE", "LG"))
        require(ent[2] > lean[2], "direction changed")
        parts.append((ent[0], lean[0], ent[0]-lean[0], ent[1]-lean[1], ent[2]-lean[2]))
    totals = list(map(sum, zip(*parts, strict=True)))
    require(len(parts) == 8 and totals == [813245, 737214, 76031, 72914, 46338], "pilot timing")
    return totals


def fingerprint(s):
    return type(s) is str and bool(re.fullmatch("[0-9a-f]{64}", s))


def stages(case):
    yield "author", "capture"
    if case != "base":
        yield "author", "stale"
    for name in ("materialize", "inspect", "issue"):
        yield "author", name
    yield "transfer", "deliver"
    for name in ("capture", "receive", "explain"):
        yield "reader", name


def validate(task, events):
    domain, arm, case = task
    old, goal = (Goal.from_file((APP / domain / key / "goal.json").read_bytes()) for key in ("base", case))
    raw = solution(domain, arm, case).read_bytes()
    base = solution(domain, arm, "base").read_bytes()
    capture = check_capture(domain, case, read(domain)[0][case], goal)
    diagnostic = diagnose(old, goal, base, arm, decode(raw) if case == "two" else None)
    end = 0
    data, elapsed = {}, defaultdict(int)
    for e, (role, name) in zip(events, stages(case), strict=True):
        require(e["role"] == role and e["operation"] == name, "wrong phase")
        require(digest(canonical({k: v for k, v in e.items() if k != "id"})) == e["id"], "event digest")
        require(type(e["start"]) is int and type(e["end"]) is int and end <= e["start"] <= e["end"],
                "overlap or negative duration")
        elapsed["between"] += e["start"] - end
        elapsed[name] += e["end"] - e["start"]
        end = e["end"]
        d = e["details"]
        require("failed" not in d, "failed attempt")
        data[name] = d
        if name == "capture":
            require(d == capture, "changed capture")
        elif name in ("inspect", "explain"):
            require(canonical(d) == canonical(diagnostic), "changed diagnosis")
        elif name == "materialize":
            require(d == dict(source=digest(raw), size=len(raw)), "changed solution")
        elif name == "deliver":
            require(d["answer"] == digest(raw) and ("packet" in d) == (arm == "ent" and case != "two"),
                    "wrong handoff")
            if "packet" in d:
                require(fingerprint(d["packet"]), "invalid packet identity")
        else:
            stale = name == "stale"
            require(d["source_sha256"] == digest(base if stale else raw) and d["goal_sha256"] == goal.identity
                    and fingerprint(d["stdout"]), "wrong bound attempt")
            if not stale and case == "two":
                require(sorted(d["readings"]) == sorted(diagnostic["possible"]), "different readings")
                continue
            require(d["review_sha256"] == REFERENCE and d["policy"] == POLICY
                    and d["raw_goal_sha256"] == digest(goal.raw) and type(d["code"]) is int
                    and d["lean"] == "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9", "different verifier")
            if stale:
                require(d["code"] == 1 and (d["stage"], d["reason"]) == expected(domain, case, arm),
                        "wrong refusal")
            else:
                require(d["code"] == 0 and d["stage"] == ("issue" if name == "issue" else "audit")
                        and fingerprint(d["statement"]) and isinstance(d["axioms"], list)
                        and len(d["axioms"]) == len(set(d["axioms"]))
                        and set(d["axioms"]) <= {"propext", "Quot.sound"}
                        and type(d["declarations"]) is int and d["declarations"] > 0, "invalid proof result")
    require(all(data["receive"][k] == v for k, v in data["issue"].items()
                if k not in ("stage", "stdout", "stderr")), "receipt differs")
    require(sum(elapsed.values()) == end, "unaccounted time")
    return dict(total=end, **elapsed)


def score(lines):
    header, *events = (decode(line) for line in lines)
    require(header["format"] == "entalith.handoff/1" and header["clock"] == "monotonic_ns"
            and header["review"] == REFERENCE, "wrong series")
    result, endpoints = {}, {}
    for (actual, group), task in zip(groupby(events, lambda e: tuple(e["task"])), order(), strict=True):
        require(actual == task, "different task order")
        group = list(group)
        result[task] = validate(task, group)
        domain, _, case = task
        receipt, = (e["details"] for e in group if e["operation"] == "receive")
        # The statement field hashes the names used by the statement.
        # It cannot replace the separately selected question.
        answer = (tuple(sorted(receipt["readings"])) if case == "two" else
                  (receipt["statement"], tuple(sorted(receipt["axioms"]))))
        claim = (receipt["goal_sha256"], answer)
        require(endpoints.setdefault((domain, case), claim) == claim, "different endpoints across tools")
    return result


def display(results):
    def ms(ns):
        return f"{ns / 1e6:.1f}"
    keys = ["total", "capture", "stale", "materialize", "inspect", "issue", "deliver", "receive",
            "explain", "between"]
    print("| Task | " + " | ".join(keys) + " |")
    print("| --- |" + " ---: |" * len(keys))
    for task, data in results.items():
        print("| " + " ".join(task) + " | " + " | ".join(ms(data[k]) if k in data else "—"
                                                         for k in keys) + " |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("series", type=Path, nargs="?", default=Path(__file__).with_name("reference.jsonl"))
    args = p.parse_args()
    print("Historical edit totals (ms)", historical())
    print("Diagnosis controls", len(controls()))
    display(score(args.series.read_bytes().splitlines()))
