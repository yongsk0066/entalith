"""Coordinator-only assignments and analysis for a future registration.

The public tests use synthetic clocks. No participant data are included.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "maintenance"), str(HERE.parents[1] / "tools")]
from effort import SELECTION, identity, natural, refusal_criterion, require, seal, trial
from goals import decode
from human import check_primary, feasibility, feasibility_edits, plan, positions, primary_edits, tail

DOMAINS = ("join", "literal")
COHORTS = ("primary", "replication")


def assignments():
    # Only the coordinator sees the outcomes and internal position keys.
    pilot = feasibility_edits(feasibility())
    schedules = [row for i in range(8) for row in primary_edits(list(positions(i)))]
    check_primary(schedules)
    result = {}
    for domain in DOMAINS:
        for i, row in enumerate(pilot):
            result[f"pilot-{domain}-{i:02}"] = [("pilot", domain, *x) for x in row]
    for phase in COHORTS:
        for i, order in enumerate(schedules):
            result[f"{phase}-{i:02}"] = [(phase, *x) for x in order]
    return result


def timing(block):
    """An arm's two elapsed times in disclosure order. B is the base."""
    rows = block["times"]
    return [block["setup"] + block["orientation"] + rows["B"]["elapsed"], *(rows[k]["elapsed"] for k in block["order"])]


def recovery(direct, assisted):
    """First cumulative lead, subsequent losses of the lead, and sustained lead."""
    delta = []
    balance = 0
    for left, right in zip(direct, assisted, strict=True):
        balance += right-left
        delta.append(balance)
    first = next((i for i, n in enumerate(delta) if n < 0), None)
    lost = [i for i in range(1, len(delta)) if delta[i-1] < 0 <= delta[i]]
    stable = next((i for i in range(len(delta)) if max(delta[i:]) < 0), None)
    return dict(delta=delta, first=first, reversals=lost, sustained=stable)


def observed(blocks):
    """Keep completed and interrupted trials even if another block never began."""
    for block in blocks:
        if block is not None:
            yield from (task for task in block["times"].values() if task is not None)


def compare(blocks):
    """Require a fully comparable pair. Keep incomplete assignments in the denominator."""
    if blocks is None:
        return dict(win=False, comparable=False, stop=False, missing=True)
    require(set(blocks) == {"LE", "EG"}, "both tool blocks required")
    le, eg = blocks["LE"], blocks["EG"]
    cells = list(observed((le, eg)))
    stop = any(cell["stop"] for cell in cells)
    if any(block is None or None in block["times"].values() for block in (le, eg)):
        return dict(win=False, comparable=False, stop=stop, missing=True)
    valid = all(cell["eligible"] for cell in cells) and not stop
    diff = {k: eg["times"][k]["elapsed"]-le["times"][k]["elapsed"] for k in "RL"}

    def total(block):
        return sum(block["times"][k]["elapsed"] for k in "RL")

    win = valid and max(diff.values()) < 0 and 10 * total(eg) <= 9 * total(le)
    return dict(win=win, comparable=valid, stop=stop, missing=False,
                matched_order=le["order"] == eg["order"], differences=diff,
                signal=any(cell["cue"] for cell in cells),
                cumulative=recovery(timing(le), timing(eg)) if valid else None)


def interval(n, k):
    """Two-sided 95 percent Clopper-Pearson interval by monotone tail inversion."""
    def invert(successes):
        if not successes:
            return 0.0
        low, high = 0., 1.
        for _ in range(60):
            mid = (low + high)/2
            if tail(n, successes, mid) < .025:
                low = mid
            else:
                high = mid
        return (low + high)/2
    return [invert(k), 1 - invert(n-k)]


def sensitivity(rows):
    """Keep the direction of a paired difference visible in small or incomplete strata."""
    valid = [r for r in rows if r["comparable"]]
    wins = sum(r["win"] for r in rows)
    missing = sum(r["missing"] for r in rows)
    return dict(assigned=len(rows), wins=wins, comparable=len(valid), missing=missing,
                possible_wins=[wins, wins + missing],
                median_differences={k: median(r["differences"][k] for r in valid)
                                    for k in "RL"} if valid else None)


def cell(rows):
    require(len(rows) == 32, "retain all planned assignments")
    wins = sum(row["win"] for row in rows)
    summary = sensitivity(rows)
    stop = any(row["stop"] for row in rows)
    medians = summary["median_differences"]
    return dict(**summary, total=len(rows), stop=stop,
                by_order={label: sensitivity([r for r in rows if r["matched_order"] is flag])
                          for label, flag in (("same", True), ("opposite", False))},
                by_eg_form={form: sensitivity([r for r in rows if r["eg_form"] == form]) for form in "AB"},
                no_reported_cue=sensitivity([r for r in rows if r.get("signal") is False]),
                interval=interval(len(rows), wins),
                thresholds_met=bool(not summary["missing"] and not stop and wins >= plan(32)[0]
                                    and medians and max(medians.values()) < 0))


def score_block(label, registration, entry):
    """Check actual tool, task, expected fork order and each trial before pairing."""
    if entry is None:
        return None
    phase, domain, arm, form, first = label
    require(entry["label"] == list(label) and natural(entry["setup"]) and natural(entry["orientation"]),
            "incorrect assignment")
    order = "RL" if first == "R" else "LR"
    tasks = entry["tasks"]
    require(type(tasks) is list and len(tasks) == 3, "incomplete task list")
    result = {}
    for kind, task in zip("B"+order, tasks, strict=True):
        if task is None:
            result[kind] = None
            continue
        key = "/".join((phase, domain, form, kind))
        selected = registration["forms"][key]
        require(selected["kind"] == kind and task["task"] == key, "wrong outcome order")
        target = {**selected, "tools": registration["tools"][arm]}
        if kind != "B":
            target["prior"] = task["base_source"]
            require(tasks[0] is not None and identity(target["prior"]) and target["prior"] == tasks[0]["exit_source"],
                    "the edit must start from this base")
            target["refusal"] = target["refusals"][arm]
        trace = task["trace"]
        record = trial(target, trace)
        if record["valid"]:
            require(record["evidence"] == task["exit_source"], "wrong final source")
        if arm != "EG" and any(k in record["attempts"] for k in ("preview", "apply")):
            record.update(eligible=False, assisted=True)
        result[kind] = record
    return dict(setup=entry["setup"], orientation=entry["orientation"], order=order, times=result)


def validate(registration, inventory):
    expected, bases = set(), set()
    for blocks in inventory.values():
        for phase, domain, arm, form, _ in blocks:
            settings = registration["tools"][arm]
            require(set(settings) == {"author", "reader"} and all(map(identity, settings.values())),
                    "tools must be pinned by role")
            base = "/".join((phase, domain, form))
            bases.add(base)
            for k in "BRL":
                key = base + "/" + k
                expected.add(key)
                target = registration["forms"][key]
                require(target["kind"] == k and target["endpoint"] == ("pair" if k == "L" else "proof")
                        and all(identity(target[x]) for x in SELECTION),
                        "missing task commitments")
                if k != "B":
                    require(refusal_criterion(target["refusals"][arm]), "missing stale control")
    forms = registration["forms"]
    require(set(forms) == expected and len({forms[k]["program"] for k in expected}) == len(expected),
            "missing or repeated program")
    for name in bases:
        require(len({forms[name+"/"+k]["question"] for k in "BRL"}) == 3, "unchanged selection")
    require(all(identity(registration[k]) for k in ("rubric", "instructions", "dependencies")),
            "incomplete registration")


def pilot_contrasts(phase, blocks):
    """Feasibility uses five different forms per pair and never contributes wins."""
    by_arm = {arm: block for (_, _, arm, _, _), block in zip(phase, blocks, strict=True)}
    result = {}
    for first, second in (("LE", "LC"), ("EE", "EC"), ("EC", "LC"), ("EG", "EE")):
        def valid(arm):
            block = by_arm[arm]
            return block is not None and all(item is not None and item["eligible"]
                                              for item in block["times"].values())

        def times(arm):
            return {k: item["elapsed"] for k, item in by_arm[arm]["times"].items()}

        key = first + "-" + second
        result[key] = None
        if valid(first) and valid(second):
            a, b = times(first), times(second)
            result[key] = {k: a[k]-b[k] for k in "BRL"}
    return result


def preflight(registration, pin):
    """Check the coordinator's commitments before any participant data exist."""
    require(identity(pin) and seal(registration) == pin, "registration differs from independent selection")
    roster = assignments()
    validate(registration, roster)
    return roster


def score(registration, trials, pin):
    roster = preflight(registration, pin)
    require(set(trials) == set(roster), "report missing positions explicitly")
    cells = {f"{cohort}-{d}": [] for cohort in COHORTS for d in DOMAINS}
    records, stopped, pilot = {}, [], {}
    for slot, assignment in roster.items():
        raw = trials[slot]
        blocks = None
        if raw is not None:
            require(type(raw) is list and len(raw) == len(assignment), "missing block")
            blocks = [score_block(label, registration, row) for label, row in zip(assignment, raw, strict=True)]
            if any(task["stop"] for task in observed(blocks)):
                stopped.append(slot)
        records[slot] = blocks
        phase = assignment[0][0]
        if phase == "pilot":
            pilot[slot] = None if blocks is None else pilot_contrasts(assignment, blocks)
        else:
            for d in DOMAINS:
                by_arm = None if blocks is None else {label[2]: item for label, item in
                        zip(assignment, blocks, strict=True) if label[1] == d}
                # Assignment is known even for a withdrawal. Keep those
                # positions in both sensitivity denominators.
                pair = compare(by_arm)
                allocated = {a: (f, first) for _, domain, a, f, first in assignment if domain == d}
                pair.update(slot=slot, eg_form=allocated["EG"][0],
                            matched_order=allocated["EG"][1] == allocated["LE"][1])
                cells[f"{phase}-{d}"].append(pair)
    return dict(stop=stopped, cells={k: cell(v) for k, v in cells.items()},
                pilot=pilot, pairs=cells, records=records)


def read(path):
    return decode(path.read_bytes(), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assignments", action="store_true", help="coordinator view with outcomes")
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--trials", type=Path)
    parser.add_argument("--pin", help="independently published digest of canonical registration")
    args = parser.parse_args()
    if args.assignments and not any((args.registration, args.trials, args.pin)):
        data = assignments()
    elif not args.assignments and args.registration and args.pin and args.trials is None:
        registration = read(args.registration)
        roster = preflight(registration, args.pin)
        data = dict(registration=args.pin, planned_positions=len(roster), programs=len(registration["forms"]))
    elif not args.assignments and all((args.registration, args.trials, args.pin)):
        data = score(read(args.registration), read(args.trials), args.pin)
    else:
        parser.error("choose assignments or a registration and pin, optionally with trials")
    print(json.dumps(data, sort_keys=True, indent=2, allow_nan=False))
