"""Recompute paired wall times and manual edits from the study record."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "authoring"))
from line_counts import MODIFIERS, distance, edits, texts

WITNESS = re.compile(MODIFIERS + r"def\s+[^:]+:\s*(?:[\w\x27]+\.)*Witness\s*:=")

ORDER = [f"{app}-{route}-{task}"
         for app, routes in (("join", ("ent", "lean")), ("registry", ("lean", "ent")))
         for route in routes for task in (("base", "one", "two") if route == "ent"
                                          else ("base", "two", "one"))]
MILLISECOND = timedelta(milliseconds=1)


def require(ok, name):
    if not ok:
        raise ValueError(name)


def instant(text):
    date = datetime.fromisoformat(text)
    require(date.utcoffset() == timedelta(0), "expected UTC")
    return date


def timeline(row):
    tag = row["case"]
    start, hand, sent, end = map(lambda k: instant(row[k]),
                                 ("released", "submitted", "delivered", "decided"))
    require(start <= hand <= sent <= end, tag + " handoff order")
    limit = (120 if tag.endswith("-base") else 60) * 60_000
    elapsed = (end - start) // MILLISECOND
    require(type(row["correct"]) is bool and type(row["assisted"]) is bool, tag + " decisions")
    return dict(author_ms=(hand - start) // MILLISECOND,
                handoff_ms=(sent - hand) // MILLISECOND,
                recipient_ms=(end - sent) // MILLISECOND,
                wall_ms=elapsed, charged_ms=min(elapsed, limit), timeout=elapsed > limit,
                matched=row["correct"] and not row["assisted"] and elapsed <= limit)


def compare(rows):
    """One pair of changes per route. No inference about a population or a new user."""
    result = {}
    for app in ("join", "registry"):
        cases = {route: [rows[f"{app}-{route}-{v}"] for v in ("base", "one", "two")]
                 for route in ("ent", "lean")}
        ok = all(item["matched"] for group in cases.values() for item in group)
        costs = {route: [item["charged_ms"] for item in group] for route, group in cases.items()}
        differences = [a - b for a, b in zip(costs["ent"], costs["lean"], strict=True)]
        delta, *changes = differences
        # Repeat exactly the observed pair. Round to a whole pair and include the setup gap.
        gain = -sum(changes)
        threshold = None
        if ok and gain > 0:
            threshold = max(0, (delta + gain - 1) // gain)
        result[app] = dict(matched=ok, ent_minus_lean_ms=differences,
                           median_change_ms={k: median(v[1:]) for k, v in costs.items()},
                           median_paired_delta_ms=median(changes),
                           pairs_to_recover_initial_gap=threshold)
    return result


def code(folder):
    """Only count the actual reviewed scripts and submitted drafts. Do not run any."""
    sources = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix in (".ent", ".lean", ".json"):
            data = path.read_bytes()
            sources[sha256(data).hexdigest()] = data.decode()
    return sources


def evidence_lines(source, lean):
    """Sensitivity check. Lean defines each witness before the theorem."""
    if not source:
        return []
    lines, proof = texts(source, lean)
    if lean:
        for i, s in enumerate(lines):
            if WITNESS.match(s):
                return [v for v in lines[i:] if v.strip() != "end Study"]
    return proof


def changes(old, drafts, lean):
    current = old
    walked = dict(all=0, proof=0)
    for draft in drafts:
        part = edits(current, draft, lean)
        for k in walked:
            walked[k] += part[k]
        current = draft
    final = edits(old, current, lean)
    final["including_witness"] = distance(evidence_lines(old, lean), evidence_lines(current, lean))
    return dict(final=final, attempted=walked)


def measure(row, folder, sources):
    tag = row["case"]
    app, route, task = tag.split("-")
    result = timeline(row)
    conflict = row["decision"] == "conflict"
    require(row["decision"] in {"conflict", "verified"}, tag + " decision")
    source = "Study.lean" if route == "lean" else "proof.ent"
    reply = folder / tag / ("pair.json" if conflict else source)
    expected = sha256(reply.read_bytes()).hexdigest()
    goal = sha256((HERE / app / task / "goal.json").read_bytes()).hexdigest()
    old = "" if task == "base" else (folder / f"{app}-{route}-base" / source).read_text()
    accepted = {"author": False, "recipient": False}
    time = {role: 0 for role in accepted}
    attempts = {role: 0 for role in accepted}
    drafts = []
    stale = False
    previous = instant(row["released"])
    packet = None
    for event in row["attempts"]:
        role, mode = event["role"], event["mode"]
        author = role == "author"
        require(role in accepted and type(event["code"]) is int, tag + " role or exit code")
        lower, upper = ("released", "submitted") if author else ("delivered", "decided")
        start, end = instant(event["start"]), instant(event["end"])
        require(previous <= start and instant(row[lower]) <= start <= end <= instant(row[upper]),
                tag + " attempt outside interval or in the wrong order")
        previous = end
        # Separate monotonic timer and UTC instants are rounded to milliseconds.
        ms = event["elapsed_ms"]
        require(type(ms) is int and ms >= 0 and abs((end - start) // MILLISECOND - ms) <= 1,
                tag + " inconsistent elapsed time")
        require(mode in (("direct", "conflict") if route == "lean" else
                         ("verify", "audit", "conflict")), tag + " route")
        digest = event["source"]
        require(event["goal"] == goal and digest in sources, tag + " source or goal")
        time[role] += event["elapsed_ms"]
        attempts[role] += 1
        if author and mode in ("verify", "direct"):
            drafts.append(sources[digest])
        if author and old and sources[digest] == old and event["code"] == 1:
            require(mode == ("direct" if route == "lean" else "verify") and attempts[role] == 1,
                    tag + " expected the first check to retry the original source")
            stale = True
        if event["code"] == 0 and digest == expected:
            if mode == "verify" and author:
                packet = event["issued"]
            if mode == "audit":
                require(packet and packet == event["packet"], tag + " packet replacement")
            if mode == ("conflict" if conflict else ("direct" if route == "lean" else "audit")):
                accepted[role] = True
    if result["matched"]:
        require(all(accepted.values()), tag + " missing reproduction")
        require(not old or stale, tag + " missing base refusal")
    if not conflict:
        require(drafts and drafts[-1] == reply.read_text(), tag + " different submission")
    result.update(attempts=attempts, attempt_ms=time, stale=stale, packet=packet,
                  edits=changes(old, drafts, route == "lean"),
                  counterexample_bytes=reply.stat().st_size if conflict else 0,
                  counterexample_lines=len(reply.read_text().splitlines()) if conflict else 0)
    return result


def review(records, folder):
    require([r["case"] for r in records] == ORDER, "task order")
    for a, b in zip(records, records[1:]):
        require(instant(a["decided"]) <= instant(b["released"]), "overlap")
    sources = code(folder)
    rows = {r["case"]: measure(r, folder, sources) for r in records}
    return dict(rounds=rows, pairs=compare(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = review(json.loads((HERE / "trials.json").read_bytes()), HERE / "submissions")
    text = json.dumps(data, indent=2, sort_keys=True) + "\n"
    if args.out:
        with args.out.open("x") as file:
            file.write(text)
    else:
        require(text == (HERE / "effort.json").read_text(), "effort record changed")
    print(json.dumps(data["pairs"], indent=2))


if __name__ == "__main__":
    main()
