"""Compare the same terminal decisions after five scripted routes. No participant times."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
from statistics import median
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
from costs import APP, checksum, digest_trials, fingerprint, positive, rows
from versions import OLD
from feedback import ARMS, CASES, order
from goals import Goal
from meter import require


def read(path, preparation):
    meta, *records = rows(path)
    lock = ROOT / "review/inputs.toml"
    review = checksum(lock)
    compiler = tomllib.loads(lock.read_text())["lean_commit"]
    setup = json.loads(preparation.read_bytes())
    require(setup["review"] == review and setup["lean"] == compiler, "wrong setup")
    for kind in ("lean", "entalith"):
        require(positive(setup[kind + "_ms"]) and positive(setup[kind + "_bytes"]), kind)
    require(meta["format"] == "entalith.maintenance/1" and meta["count"] == len(records) == 100,
            "incomplete trial series")
    groups, targets, sources = {}, {}, {}
    last = client = None
    for row, task in zip(records, order(), strict=True):
        _, app, edit, arm = task
        lean, generation = arm.startswith("lean"), arm == "ent-generate"
        loss = edit == "loss"
        when = datetime.fromisoformat(row["start"])
        require(row["task"] == list(task) and row["review"] == review and when.utcoffset() is not None
                and (last is None or last < when) and positive(row["ms"]) and positive(row["peak_bytes"]), task)
        last = when
        expected = APP / app / ("two" if loss else "one") / "goal.json"
        goal = Goal.from_file(expected.read_bytes())
        outcome = row["outcome"]
        require(row["goal"] == checksum(expected) and outcome["checked"] == goal.identity, task)
        if loss:
            require(outcome["readings"] == (["1000", "1010"] if app == "join" else ["010", "110"]), task)
        else:
            require(fingerprint(outcome["statement"]) and
                    set(outcome["axioms"]) <= {"propext", "Quot.sound"}, task)
        require(targets.setdefault((app, edit), outcome) == outcome, "incomparable decisions")
        phases = row["steps"]
        require(set(phases) == {"editing", "stale", "issue", "transfer", "recipient"}
                and all(positive(p["ms"]) for p in phases.values())
                and sum(p["ms"] for p in phases.values()) <= row["ms"] + 0.01, task)
        for name in ("stale", "issue", "recipient"):
            step = phases[name]
            require(step["code"] == int(name == "stale") and positive(step["command_ms"])
                    and step["command_ms"] <= step["ms"], task)
        refusal = "type mismatch" if lean else ("epoch" if app == "join" else "equation")
        require(refusal in row["stale"], task)
        copied = phases["transfer"]
        packet = not (lean or loss)
        require(positive(copied["source"]) and fingerprint(row["source"])
                and (positive(copied["packet"]) and fingerprint(row["packet"]) if packet else
                     copied["packet"] == 0 and row["packet"] is None), task)
        if not generation:
            if loss:
                origin = APP / f"submissions/{app}-ent-two/pair.json"
            elif lean:
                origin = APP / f"submissions/{app}-lean-one/Study.lean"
            else:
                origin = APP / f"submissions/{app}-ent-one/proof.ent"
            require(checksum(origin) == row["source"] and origin.stat().st_size == copied["source"], task)
        key = app, edit, arm
        sample = row["source"], row["packet"], copied["source"], copied["packet"]
        require(sources.setdefault(key, sample) == sample, "handoff drift")
        feedback = phases["editing"]["feedback"]
        if arm in ("lean", "ent"):
            require(not feedback, "unexpected editor")
        else:
            release = feedback["client"]
            client = client or release
            require(client == release and positive(feedback["initial"]["ms"])
                    and positive(feedback["changed"]["ms"]) and positive(feedback["changed"]["line"]), task)
            require(("repaired" not in feedback if loss else positive(feedback["repaired"]["ms"])), task)
            if lean:
                require(feedback["changed"]["errors"] >= 1 and feedback["initial"]["errors"] == 0
                        and feedback["changed"]["version"] > feedback["initial"]["version"], task)
                if not loss:
                    require(feedback["repaired"]["errors"] == 0 and
                            feedback["repaired"]["version"] > feedback["changed"]["version"], task)
            else:
                p = feedback["proposal"]
                require(positive(p["ms"]) and p["offered"] == p["selected"] == int(generation and not loss)
                        and p["conflict"] is (generation and loss)
                        and p["domain"] == ("extension" if loss else "equal" if app == "join" else "overlap"),
                        task)
        groups.setdefault(key, []).append(row)
    return groups, setup, client


def table(groups):
    lines = [
        "| Program | Edit | Arm | Total s | Maximum s | Edit ms | Changed ms | Proposal ms | Stale s | Issue s | Recipient s | Δ ms | Wins |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for app, edit in sorted(CASES):
        for arm in ARMS:
            items = groups[app, edit, arm]
            steps = [e["steps"] for e in items]
            times = [e["ms"] for e in items]

            def phase(name):
                return median(r[name]["ms"] for r in steps)

            def diagnostic(key):
                fb = [r["editing"]["feedback"] for r in steps]
                return f"{median(f[key]['ms'] for f in fb):.1f}" if key in fb[0] else "—"

            against = {"lean-editor": "lean", "ent": "lean", "ent-editor": "ent", "ent-generate": "ent-editor"}
            delta = "— | —"
            if arm in against:
                base = groups[app, edit, against[arm]]
                ds = [r["ms"] - b["ms"] for r, b in zip(items, base, strict=True)]
                delta = f"{median(ds):+.1f} | {sum(d < 0 for d in ds)}/5"
            lines.append(f"| {app} | {edit} | {arm} | {median(times)/1000:.3f} | {max(times)/1000:.3f} | "
                         f"{phase('editing'):.1f} | {diagnostic('changed')} | {diagnostic('proposal')} | "
                         f"{phase('stale')/1000:.3f} | {phase('issue')/1000:.3f} | "
                         f"{phase('recipient')/1000:.3f} | {delta} |")
    return "\n".join(lines)


def cumulative(groups, repairs, setup):
    """Add one observed installation to each alternative. Compare matching prefixes only."""
    require(setup.get("previous") == OLD and positive(setup["previous_ms"])
            and positive(setup["previous_bytes"]), "include --previous during setup")
    native = setup["entalith_ms"]
    lean = setup["lean_ms"]
    comparisons = [
        (repairs, "rebuild", "previous", native, setup["previous_ms"]),
        (repairs, "translate", "rebuild", native, native),
        (repairs, "witness", "rebuild", native, native),
        (groups, "lean-editor", "lean", lean, 0),
        (groups, "ent", "lean", 0, 0),
        (groups, "ent-editor", "ent", native, 0),
        (groups, "ent-generate", "ent-editor", native, native),
        (groups, "ent-generate", "lean-editor", native, lean),
    ]
    lines = [
        "| Program | Route vs reference | Setup Δ s | Round 1 | 2 | 3 | 4 | 5 | Ahead through end from |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for program in ("join", "registry"):
        for data, a, b, start_a, start_b in comparisons:
            # The previous loss endpoint was a supplied pair, not a checked conflict.
            edits = ("repair",) if b == "previous" else ("repair", "loss")
            delta = (start_a - start_b) / 1000
            lead, elapsed = delta, []
            for i in range(5):
                for edit in edits:
                    x, y = (data[program, edit, arm][i] for arm in (a, b))
                    require(x["task"][0] == y["task"][0] == str(i+1), "unmatched rounds")
                    lead += (x["ms"] - y["ms"]) / 1000
                elapsed.append(lead)
            last = max((i for i, t in enumerate(elapsed, 1) if t >= 0), default=0)
            first = last + 1 if last < len(elapsed) else "—"
            times = " | ".join(f"{t:+.3f}" for t in elapsed)
            lines.append(f"| {program} | {a} vs {b} | {delta:+.3f} | {times} | {first} |")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=HERE / "feedback.jsonl")
    p.add_argument("--repairs", type=Path, default=HERE / "repairs.jsonl")
    p.add_argument("--setup", type=Path, default=HERE / "setup.json")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    groups, setup, version = read(args.input, args.setup)
    for content in table(groups), cumulative(groups, digest_trials(args.repairs), setup):
        if args.check:
            require(content in (HERE / "COSTS.md").read_text(), "refresh client comparison")
        print(content + "\n")
    print("Neovim", version, "setup", setup)
