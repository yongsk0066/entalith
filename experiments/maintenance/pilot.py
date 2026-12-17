"""Recompute the paired estimates from disclosed AI trial timings, including waits."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from itertools import accumulate
import math
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from design import TASKS, read, schedule, verify
from meter import require

COMPARISONS = (("GE", "LG"), ("EX", "LX"))
ROLES = ("author", "recipient")


def check_kit(tree, files):
    """Compare the exact materials in the cohort inventory with a chosen checkout."""
    base = tree.resolve(strict=True)
    for name, wanted in files.items():
        path = base / name
        require(name == Path(name).as_posix() and not Path(name).is_absolute()
                and ".." not in Path(name).parts and path.is_file()
                and path.resolve() == path and sha256(path.read_bytes()).hexdigest() == wanted,
                f"study file differs: {name}")
    return len(files)


def instant(text):
    parsed = datetime.fromisoformat(text)
    require(parsed.utcoffset() == timedelta(0) and parsed.microsecond % 1000 == 0, text)
    return round(parsed.timestamp() * 1000)


def positive(n):
    return type(n) in (float, int) and math.isfinite(n) and n > 0


def fingerprint(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def union(intervals):
    total, end = 0, 0
    for start, stop in sorted(intervals):
        total += max(0, stop - max(start, end))
        end = max(end, stop)
    return total


def source(label, arm, step, kind):
    ext = "json" if kind == "conflict" else "ent" if arm in ("GE", "EX") else "lean"
    return HERE / "submissions" / label / arm / (step + "." + ext)


def setup(group):
    shared, extra, sessions = 0, 0, []
    for name in ROLES:
        role = group[name]
        cost = role["installation_ms"]
        native = role["prepared_ms"]
        require(positive(cost) and (0 < native < cost if name == "author" else native == 0)
                and role["experience"], name)
        extra += native
        shared += cost - native
        start, end = map(instant, (role["start"], role["ready"]))
        require(start < end, name)
        sessions.append((start, end))
    return (shared + union(sessions)) / 4, extra


def diagnosis(text):
    """Index the explicit decision. Review the written diagnosis separately."""
    require(text.strip(), "missing diagnosis")
    first = text.strip().splitlines()[0].strip().strip("`").strip("*").lower().split()
    require(first and first[0] in ("unique", "conflict") and len(first) == (4 if first[0] == "unique" else 5)
            and first[-2] == "row" and all(re.fullmatch("[01]+", x) for x in first[1:-2]), first)
    return dict(verdict=first[0], outputs=sorted(first[1:-2]),
                first=None if first[-1] == "base" else int(first[-1]))


def check_record(details):
    for field in ("prediction", "note"):
        text = details[field + "_text"]
        require(text.strip() and sha256(text.encode()).hexdigest() == details[field + "_sha256"],
                "different decision record")
    decision = diagnosis(details["note_text"])
    require(all(details[k] == v for k, v in decision.items()), "wrong decision header")


def validate_attempts(row, role, expected, question, lo, hi):
    details = row[role]
    prediction = instant(details["prediction"])
    require(lo <= prediction <= hi and fingerprint(details["note_sha256"])
            and fingerprint(details["prediction_sha256"]), "preliminary record")
    calls = details["attempts"]
    collect, replay, other = [], [], []
    for call in calls:
        mode = call["mode"]
        start, end = map(instant, (call["start"], call["end"]))
        require(mode in {"observe", "stale", "proof", "pair", "arithmetic", "preview", "apply"}
                and prediction <= start <= end <= hi and type(call["code"]) is int
                and positive(call["elapsed_ms"]) and call["goal"] == question["question"], call)
        require(abs(end - start - call["elapsed_ms"]) <= 2, "inconsistent command clock")
        if mode == "stale":
            require(role == "author" and row["step"] != "base", "stale control")
            require(call["code"] != 0 or row["false_approval"], "unreported stale acceptance")
        require(mode not in ("preview", "apply") or (role, row["arm"]) == ("author", "GE"),
                "generation outside GE")
        target = collect if mode == "observe" else replay if mode in ("proof", "pair", "stale") else other
        target.append((start, end))
    validity = details["verdict"] == expected["decision"] and (
        sorted(details["outputs"]) == sorted(expected["readings"]) and details["first"] == expected["first_equation"])
    if row["correct"]:
        check_record(details)
        require(validity and details["diagnosis_checked"] is True, "diagnosis or reference mismatch")
        require(any(c["mode"] == "observe" and c["code"] == 0 and c["table"] == question["table"]
                    and c["matches"] == question["matches"] and fingerprint(c["program"])
                    for c in calls), "collector")
        endpoint = "pair" if expected["decision"] == "conflict" else "proof"
        require(any(c["mode"] == endpoint and c["code"] == 0 and c["source"] == row["source"]
                    and c.get("packet") == row["packet"] for c in calls), "unconfirmed answer")
    combined = collect + replay + other
    return dict(collect=union(collect), check=union(replay), other=union(other),
                commands=union(combined), overlap=sum(b-a for a, b in combined) - union(combined))


def event(row, expected, question, *, submission=None):
    label, arm, step = (row[k] for k in ("label", "arm", "step"))
    ceiling = (120 if step == "base" else 60) * 60000
    state = row["status"]
    require(state in ("complete", "timeout", "unsupported", "stopped", "no base"), state)
    flags = ["correct", "assisted", "comparable", "false_approval"]
    require(all(type(row[k]) is bool for k in flags), label)
    elapsed = instant(row["end"]) - instant(row["released"])
    require(elapsed >= 0, label)
    if state != "complete":
        require(not row["correct"] and row["failure"], state)
        return dict(ms=ceiling if state == "timeout" else elapsed, eligible=False)
    a, b, c, d = [instant(row[k]) for k in ("released", "submitted", "delivered", "end")]
    require(a < b <= c < d and elapsed <= ceiling, "unscorable time")
    if row["correct"]:
        path = submission if submission is not None else source(label, arm, step, expected["decision"])
        require(sha256(path.read_bytes()).hexdigest() == row["source"], path)
        bundled = arm in ("GE", "EX") and expected["decision"] == "unique"
        require(fingerprint(row["packet"]) if bundled else row["packet"] is None, "packet identity")
    timings = [validate_attempts(row, role, expected, question, lo, hi)
               for role, lo, hi in (("author", a, b), ("recipient", c, d))]
    return dict(ms=elapsed, author=b-a, delivery=c-b, recipient=d-c,
                after_prediction=d-instant(row["author"]["prediction"]),
                eligible=row["correct"] and row["comparable"] and not row["assisted"] and not row["false_approval"],
                **{k: sum(t[k] for t in timings) for k in timings[0]})


def review(data, controls, questions):
    require(data["format"] == "entalith.pilot/1" and fingerprint(data["review"])
            and fingerprint(data["kit"]) and set(data["participants"]) == set("1234"), "wrong cohort")
    kit = read("kit.json")
    require(sha256((HERE / "kit.json").read_bytes()).hexdigest() == data["kit"]
            and kit.get("review/inputs.toml") == data["review"]
            and all(fingerprint(h) for h in kit.values()), "study installation differed")
    costs = {pair: setup(group) for pair, group in data["participants"].items()}
    blocks, latest = {}, {}
    for row, spec in zip(data["trials"], schedule(), strict=True):
        require(tuple(row[k] for k in ("pair", "block", "label", "arm", "step")) == spec, "different order")
        pair, block, label, arm, step = spec
        ready = max(instant(data["participants"][pair][r]["ready"]) for r in ROLES)
        require(latest.get(pair, ready) <= instant(row["released"]), "overlap or unprepared participant")
        latest[pair] = instant(row["end"])
        expected = controls[label][step]
        timing = event(row, expected, questions[label + "/" + step])
        if step != "base" and row["status"] == "complete":
            base = blocks[label, arm]["base"]
            require(base["usable"], "continued a block with no accepted base")
            if row["correct"]:
                require(any(c["mode"] == "stale" and c["code"] in (1, 3)
                            and c.get("binding_checked") is True and c.get("source") == base["source"]
                            for c in row["author"]["attempts"]), "missing stale refusal of the base proof")
        timing.update(source=row.get("source"), usable=row["correct"] and not row["false_approval"])
        shared, native = costs[pair]
        timing.update(setup=shared + (native if arm == "GE" else 0), kind=expected["decision"])
        blocks.setdefault((label, arm), {})[step] = timing
    return blocks


def cell(*items):
    return "| " + " | ".join(map(str, items)) + " |"


def seconds(value):
    return f"{value / 1000:+.3f}"


def activity(blocks):
    """Absolute costs by workflow. Keep failures charged even without a phase split."""
    rows = [cell("Domain", "Arm", "Base s", "Eligible edits", "Charged s", "Author s", "Delivery s",
                 "Recipient s", "Collection s", "Checks s", "Commands s", "Outside commands s"),
            cell("---", "---", *(["---:"] * 10))]
    for domain in ("join", "literal"):
        for arm in ("LG", "GE", "LX", "EX"):
            selected = [b for (label, a), b in blocks.items() if a == arm and label.endswith("/" + domain)]
            edits = [q for b in selected for step, q in b.items() if step != "base"]
            require(len(selected) == 2 and len(edits) == 4, "incomplete activity denominator")
            total = sum(q["ms"] for q in edits)
            base = sum(b["base"]["ms"] for b in selected)
            phases = ["—"] * 7
            if all("commands" in q for q in edits):
                values = [sum(q[k] for q in edits) for k in
                          ("author", "delivery", "recipient", "collect", "check", "commands")]
                require(sum(values[:3]) == total and values[-1] <= total - values[1], "phase accounting")
                phases = [f"{v/1000:.3f}" for v in [*values, total - values[-1]]]
            rows.append(cell(domain, arm, f"{base/1000:.3f}", f"{sum(q['eligible'] for q in edits)}/4",
                             f"{total/1000:.3f}", *phases))
    return "\n".join(rows)


def first_edits(orders, controls):
    """How informative was the first outcome without inspecting the later code?"""
    rows = [cell("Pair", "Forks in block order", "First outcomes", "Same as block 1 in blocks 2–4"),
            cell("---:", "---", "---", "---:")]
    for pair, group in orders.items():
        kinds = [controls[label][edits[0]]["decision"] for label, _, edits in group]
        matches = kinds[1:].count(kinds[0])
        rows.append(cell(pair, " ".join(e for _, _, e in group),
                         " ".join({"unique": "R", "conflict": "L"}[k] for k in kinds),
                         f"{matches}/{len(kinds) - 1}"))
    return "\n".join(rows)


def attempts(trials):
    """Summarize the historical commands separately from scoring the decisions."""
    modes = ("observe", "arithmetic", "stale", "preview", "apply", "proof", "pair")
    rows = [cell("Arm", "Attempts", "Collect", "Arithmetic", "Stale", "Preview", "Apply", "Proof",
                 "Pair", "Other nonzero"), cell("---", *(["---:"] * 9))]
    counts = defaultdict(Counter)
    programs = defaultdict(set)
    for row in trials:
        totals = counts[row["arm"]]
        for role in ROLES:
            for c in row.get(role, {}).get("attempts", []):
                mode = c["mode"]
                require(mode in modes, "unknown command")
                totals[mode] += 1
                totals["nonzero"] += mode != "stale" and c["code"] != 0
                if mode == "observe" and c["code"] == 0:
                    require(fingerprint(c["program"]), "invalid collector digest")
                    programs[row["label"], row["step"]].add(c["program"])
    for ent, lean in COMPARISONS:
        for arm in (lean, ent):
            values = [counts[arm][m] for m in modes]
            rows.append(cell(arm, sum(values), *values, counts[arm]["nonzero"]))
    single = sum(len(group) == 1 for group in programs.values())
    return "\n".join(rows) + f"\n\n{single} of {len(programs)} observed questions had one executable digest each."


def loss_costs(blocks):
    """Post hoc. Hold all time outside GE commands and the entire LG comparison fixed."""
    rows = [cell("Two losses", "GE − LG s", "GE commands s", "GE collection s",
                 "Δ keeping collection s", "Δ without commands s"),
            cell("---", *(["---:"] * 5))]
    for domain in ("join", "literal"):
        losses = [(item, blocks[label, "LG"][step])
                  for (label, arm), group in blocks.items() if arm == "GE" and label.endswith("/" + domain)
                  for step, item in group.items() if step != "base" and item["kind"] == "conflict"]
        require(len(losses) == 2 and all(other["kind"] == "conflict" for _, other in losses),
                "expected two matched losses")
        if not all(a["eligible"] and b["eligible"] for a, b in losses):
            rows.append(cell(domain, *(["—"] * 5)))
            continue
        delta = sum(a["ms"] - b["ms"] for a, b in losses)
        commands = sum(a["commands"] for a, _ in losses)
        collect = sum(a["collect"] for a, _ in losses)
        require(all(0 <= a["collect"] <= a["commands"] <= a["ms"] for a, _ in losses),
                "loss accounting")
        rows.append(cell(domain, seconds(delta), f"{commands/1000:.3f}", f"{collect/1000:.3f}",
                         seconds(delta - commands + collect), seconds(delta - commands)))
    return "\n".join(rows)


def describe(differences):
    if not differences:
        return "—"
    return seconds(median(differences))


def sensitivity(blocks):
    """Post hoc only. Drop the interval before each written author prediction, symmetrically."""
    rows = [cell("After prediction", "Domain", "Median s", "North", "South", "Repair", "Loss"),
            cell("---", "---", *(["---:"] * 5))]
    for ent, lean in COMPARISONS:
        for domain in ("join", "literal"):
            changes = []
            for label in sorted(t for t in TASKS if t.endswith("/" + domain)):
                for step in ("x", "y"):
                    e, d = (blocks[label, arm][step] for arm in (ent, lean))
                    if e["eligible"] and d["eligible"]:
                        changes.append((label.split("/")[0], e["kind"],
                                        e["after_prediction"] - d["after_prediction"]))
            values = ["—"] * 5
            if len(changes) == 4:
                values = [describe([v for p, k, v in changes if not key or key in (p, k)])
                          for key in ("", "north", "south", "unique", "conflict")]
            rows.append(cell(ent + " vs " + lean, domain, *values))
    return "\n".join(rows)


def tables(blocks):
    main = [cell("Contrast", "Pack", "Domain", "Edit", "Outcome", "Ent s", "Lean s",
                 "Elapsed Δ", "Author Δ", "Transfer Δ", "Recipient Δ", "Collector Δ", "Checks Δ", "Eligible"),
            cell("---", "---", "---", "---", "---", *(["---:"]*8), "---")]
    totals = [cell("Contrast", "Pack", "Domain", "Order", "Base Δ", "First Δ", "Both Δ",
                   "Setup Δ", "Base with setup", "First with setup", "Both with setup"),
              cell("---", "---", "---", "---", *(["---:"]*7))]
    rule = [cell("Contrast", "Domain", "Scored", "Median s", "Range s", "North", "South",
                 "Repair", "Loss", "Pilot criterion"),
            cell("---", "---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---")]
    for ent, lean in COMPARISONS:
        name = ent + " vs " + lean
        for domain in ("join", "literal"):
            diff, eligible = [], True
            for label in sorted(t for t in TASKS if t.endswith("/" + domain)):
                pack = label.split("/")[0]
                a, b = blocks[label, ent], blocks[label, lean]
                require(list(a) == list(b), "unmatched change order")
                setup_cost = a["base"]["setup"] - b["base"]["setup"]
                cumulative = list(accumulate(a[t]["ms"] - b[t]["ms"] for t in a))
                totals.append(cell(name, pack, domain, "".join(list(a)[1:]), *map(seconds, cumulative),
                                   seconds(setup_cost), *(seconds(v + setup_cost) for v in cumulative)))
                for step in a:
                    e, d = a[step], b[step]
                    paired = e["eligible"] and d["eligible"]
                    eligible &= paired
                    if step == "base":
                        continue
                    if paired:
                        diff.append((pack, e["kind"], e["ms"] - d["ms"]))
                    columns = [seconds(e[k] - d[k]) if k in e and k in d else "—"
                               for k in ("ms", "author", "delivery", "recipient", "collect", "check")]
                    main.append(cell(name, pack, domain, step, "loss" if e["kind"] == "conflict" else "repair",
                                     f"{e['ms']/1000:.3f}", f"{d['ms']/1000:.3f}", *columns,
                                     "yes" if paired else "no"))
            all_delta = [v for _, _, v in diff]
            slices = [[v for p, k, v in diff if target in (p, k)]
                      for target in ("north", "south", "unique", "conflict")]
            passes = eligible and len(diff) == 4 and all(len(g) == 2 and median(g) < 0 for g in slices)
            extent = f"{seconds(min(all_delta))} to {seconds(max(all_delta))}" if diff else "—"
            rule.append(cell(name, domain, f"{len(diff)}/4", describe(all_delta), extent,
                             *map(describe, slices), "met" if passes else "open"))
    return "\n\n".join("\n".join(part) for part in (main, rule, totals))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument("--kit", type=Path, help="also check the files in the original study checkout")
    args = p.parse_args()
    if args.kit:
        print(check_kit(args.kit, read("kit.json")), "study files matched")
    data = read("trials.json")
    controls = read("oracle.json")
    blocks = review(data, controls, verify())
    result = "\n\n".join((tables(blocks), activity(blocks), sensitivity(blocks),
                          loss_costs(blocks), attempts(data["trials"]),
                          first_edits(read("order.json"), controls)))
    if args.check:
        page = (HERE / "PILOT.md").read_text()
        for block in result.split("\n\n"):
            require(block in page, "stale AI comparison")
    print(result)
