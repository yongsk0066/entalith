"""Check the registered machine comparisons and rebuild the numerical tables."""
from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from goals import Goal, canonical
import repairs
from meter import require
import versions

ROOT = HERE.parents[1]
APP = ROOT / "experiments/application"


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def checksum(name):
    return sha256(name.read_bytes()).hexdigest()


def fingerprint(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def check_fresh(path):
    head, *pairs = rows(path)
    old, new = head["builds"]
    require(head["format"] == "entalith.fresh-study/1" and old["review"] == versions.OLD
            and new == versions.check(ROOT) and old["lean"] == new["lean"]
            and old["source"] == new["source"], "different fresh builds")
    seen = {}
    for i, pair in enumerate(pairs):
        for k, item in enumerate(pair["trials"]):
            identity = (item["packet"], item["size"])
            require(fingerprint(item["packet"]) and positive(item["size"]) and positive(item["ns"])
                    and seen.setdefault(k, identity) == identity, f"pair {i+1}, arm {k}")
        require(len(pair["trials"]) == 2 and seen[0][0] != seen[1][0], "expected reissue")
    require(all(len(record["load"]) == 3 and all(type(t) in (float, int) and
                math.isfinite(t) and t >= 0 for t in record["load"]) for record in pairs), "load")
    return versions.summary(pairs)


def cumulative(path):
    _, *pairs = rows(path)
    out = ["| Pair | First | Load | 0.8 s | 0.9 s | Ratio | Running 0.8 s | Running 0.9 s |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    a = b = 0
    for i, pair in enumerate(pairs, 1):
        old, new = [r["ns"] for r in pair["trials"]]
        a += old
        b += new
        out.append(f"| {i} | {('0.8', '0.9')[pair['first']]} | {pair['load'][0]:.2f} | "
                   f"{old/1e9:.4f} | {new/1e9:.4f} | {new/old:.3f} | {a/1e9:.4f} | {b/1e9:.4f} |")
    return "\n".join(out)


def digest_trials(path, *, maps=False):
    head, *trials = rows(path)
    current = checksum(ROOT / "review/inputs.toml")
    schedule = repairs.order(maps=maps)
    require(head["format"] == "entalith.maintenance/1" and head["count"] == len(schedule)
            and len(schedule) == len(trials) == (20 if maps else 100), "incomplete schedule")
    fixed, groups = {}, {}
    previous = None
    for task, trial in zip(schedule, trials, strict=True):
        _, app, edit, arm = task
        old, loss = arm == "previous", edit == "loss"
        pair = old and loss
        when = datetime.fromisoformat(trial["start"])
        require(when.utcoffset() is not None and (previous is None or when > previous), task)
        previous = when
        require(trial["task"] == list(task) and positive(trial["ms"]) and positive(trial["peak_bytes"])
                and trial["review"] == (versions.OLD if old else current), task)
        expected = APP / app / ("two" if loss else "one") / "goal.json"
        require(trial["goal"] == checksum(expected) and fingerprint(trial["source"])
                and trial["endpoint"] == ("pair" if pair else "conflict" if loss else "agreement")
                and (trial["packet"] is None if pair else fingerprint(trial["packet"])), task)
        reason = ("expected epoch" if app == "join" else
                  "equation row count" if loss else "equation row 0")
        require(reason in trial["stale"], task)
        steps = trial["steps"]
        statuses = {"stale": 1, "preview": 2 if pair else 0, "issue": 0, "recipient": 0}
        if arm == "fallback":
            statuses["discard"] = 3
        if not loss and arm != "transport":
            statuses["select"] = 0
        require(set(steps) == statuses.keys() | {"inputs", "copy"}, task)
        for name, part in steps.items():
            require(positive(part["ms"]), task)
            if name in statuses:
                require(part["code"] == statuses[name] and positive(part["command_ms"])
                        and part["command_ms"] <= part["ms"], task)
        require(sum(s["ms"] for s in steps.values()) <= trial["ms"] + 0.01, "overlapping phases")
        inputs = steps["inputs"]
        copied = steps["copy"]
        require(inputs["retained"] == (APP / app / "base/goal.json").stat().st_size
                + (APP / f"submissions/{app}-ent-base/proof.ent").stat().st_size
                and inputs["model"] == (ROOT / f"contracts/changes/{app}-{edit}.ent").stat().st_size
                and inputs["goal"] == expected.stat().st_size
                and positive(copied["proof"]) and (copied["packet"] == 0 if pair else positive(copied["packet"])),
                task)
        if maps:
            require(canonical(trial["conclusion"]) == canonical(Goal.from_file(expected.read_bytes()).expected)
                    and trial["policy"] == "strict-constructive" and trial["axioms"] == ["propext", "Quot.sound"]
                    and positive(trial["closure"]), "different claim or assumptions")
            if arm == "transport":
                source = json.loads((ROOT / f"contracts/changes/{app}-map.json").read_bytes())
                require(trial["source"] == sha256(canonical(source) + b"\n").hexdigest(), "map changed")
        if arm in ("translate", "witness", "transport"):
            size = 4 if app == "join" else 3
            carry = trial["carry"]
            require(carry["rows"] == size and carry["witness"] is (loss or app == "join")
                    and carry["mixes"] == (size - int(loss) if arm != "witness" else 0)
                    and carry["domain"] == ("extension" if loss else "equal" if app == "join" else "overlap"),
                    task)
        else:
            require(trial["carry"] is None, task)
        key = app, edit, arm
        stable = (trial["source"], trial["packet"], trial["carry"], copied["proof"], copied["packet"])
        require(fixed.setdefault(key, stable) == stable, "different handoff on repetition")
        groups.setdefault(key, []).append(trial)
    if not maps:
        for app, edit in repairs.CASES:
            require(fixed[app, edit, "fallback"] == fixed[app, edit, "rebuild"], "fallback differs")
    return groups


def table(path, *, maps=False):
    groups = digest_trials(path, maps=maps)
    arms = repairs.MAP_ARMS if maps else repairs.ARMS
    out = [
        "| Program | Edit | Route | Total s | Maximum s | Refusal s | Proposal ms | Issue s | Receipt s | Peak MiB | Sent B | Paired ms | Wins |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    ]
    for app, edit in sorted(repairs.MAP_CASES if maps else repairs.CASES):
        base = groups[app, edit, arms[0]]
        for arm in arms:
            sequence = groups[app, edit, arm]
            deltas = [s["ms"] - b["ms"] for s, b in zip(sequence, base, strict=True)]
            comparable = arm != arms[0] and sequence[0]["endpoint"] == base[0]["endpoint"]
            total = [s["ms"] / 1000 for s in sequence]
            peak = max(s["peak_bytes"] for s in sequence) / (1 << 20)
            size = sequence[0]["steps"]["copy"]

            def elapsed(*names):
                return median(sum(s["steps"].get(name, {}).get("ms", 0) for name in names)
                              for s in sequence)

            vs = (f"{median(deltas):+.1f} | {sum(d < 0 for d in deltas)}/5"
                  if comparable else "— | —")
            out.append(f"| {app} | {edit} | {arm} | {median(total):.3f} | {max(total):.3f} | "
                       f"{elapsed('stale')/1000:.3f} | {elapsed('preview', 'select', 'discard'):.1f} | "
                       f"{elapsed('issue')/1000:.3f} | {elapsed('recipient')/1000:.3f} | "
                       f"{peak:.1f} | {size['proof'] + size['packet']} | {vs} |")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=HERE / "versions.jsonl")
    parser.add_argument("--repairs", type=Path, default=HERE / "repairs.jsonl")
    parser.add_argument("--maps", type=Path, default=HERE / "transfers.jsonl")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fresh = check_fresh(args.pairs)
    pairs = cumulative(args.pairs)
    data = table(args.repairs)
    transfers = table(args.maps, maps=True)
    if args.check:
        body = (HERE / "COSTS.md").read_text()
        require(all(t in body for t in (pairs, data, transfers)), "refresh cost tables")
    print(pairs + "\n")
    print(data + "\n")
    print(transfers)
    print(json.dumps(fresh, sort_keys=True))


if __name__ == "__main__":
    main()
