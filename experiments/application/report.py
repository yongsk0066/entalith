"""Recompute the effort tables. Historical times come from the participant record."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from effort import ORDER, instant, require, review
from line_counts import distance


def cells(*values):
    return "| " + " | ".join(map(str, values)) + " |"


def seconds(ms):
    return f"{ms / 1000:.3f}"


def integration(raw):
    """Inspect the participants' measurement code as inert text, without importing it."""
    require(raw.startswith(b"=== ") and raw.endswith(b"\n"), "script archive")
    parts = raw[4:-1].split(b"\n=== ")
    scripts = {}
    keys = [(tag, role) for tag in ORDER for role in ("author", "recipient")]
    for key, part in zip(keys, parts, strict=True):
        header, _, body = part.partition(b"\n")
        tag, role, name, digest = header.decode("ascii").split()
        require((tag, role) == key and name.endswith(".py"), tag + " script order")
        require(sha256(body + b"\n").hexdigest() == digest, tag + " script digest")
        scripts[key] = [s for s in body.decode().splitlines() if s.strip() and not s.lstrip().startswith("#")]
    table = [cells("Round", "Author lines", "Changed", "Recipient lines", "Changed"),
             cells("---", *(["---:"] * 4))]
    for tag in ORDER:
        base = tag.rsplit("-", 1)[0] + "-base"
        row = []
        for role in ("author", "recipient"):
            current = scripts[tag, role]
            before = [] if tag == base else scripts[base, role]
            row.extend((len(current), distance(before, current)))
        table.append(cells(tag, *row))
    return "\n".join(table)


def tables(rows):
    scores = review(rows, HERE / "submissions")
    require(scores == json.loads((HERE / "effort.json").read_bytes()), "different scores")
    split = [cells("Round", "Author", "Transfer", "Recipient", "Total", "Author checks", "Recipient checks"),
             cells("---", *(["---:"] * 6))]
    edits = [cells("Round", "Source", "Proof", "With witness", "Pair lines", "Attempts", "Stale"),
             cells("---", *(["---:"] * 6))]
    for row in rows:
        tag = row["case"]
        score = scores["rounds"][tag]
        require(instant(row["released"]) > instant("2026-12-16T02:30:22Z"), "early reveal")
        counts = Counter(x["code"] for x in row["attempts"])
        failures = int(not tag.endswith("base"))
        require(counts[1] == failures and set(counts) <= {0, 1}, tag + " failures")
        require(score["matched"], tag + " did not reproduce")
        split.append(cells(tag, *(seconds(score[k + "_ms"]) for k in
                                  ("author", "handoff", "recipient", "wall")),
                           seconds(score["attempt_ms"]["author"]), seconds(score["attempt_ms"]["recipient"])))
        end = score["edits"]["final"]
        edits.append(cells(tag, *(end[k] for k in ("all", "proof", "including_witness")),
                           score["counterexample_lines"], len(row["attempts"]), counts[1]))
    pairs = [cells("Domain", "Route", "Base", "Repair", "Conflict", "Median change", "Excluding transfer"),
             cells("---", "---", *(["---:"] * 5))]
    audits = {row["case"]: sum(event["elapsed_ms"] for event in row["attempts"]
                                if event["role"] == "author" and event["mode"] == "audit")
              for row in rows}
    sensitivity = [cells("Domain", "Base audit", "Repair audit", "Adjusted median", "Gap to Lean"),
                   cells("---", *(["---:"] * 4))]
    for domain, label in (("join", "Join"), ("registry", "Literals")):
        for method, title in (("ent", "Entalith"), ("lean", "Direct Lean")):
            prefix = domain + "-" + method
            base, *changed = [scores["rounds"][prefix + "-" + name] for name in ("base", "one", "two")]
            summary = scores["pairs"][domain]
            gap = summary["median_change_ms"][method]
            adjusted = median(x["wall_ms"] - x["handoff_ms"] for x in changed)
            pairs.append(cells(label, title, seconds(base["wall_ms"]),
                               *(seconds(x["wall_ms"]) for x in changed), f"{gap / 1000:.4f}",
                               f"{adjusted / 1000:.4f}"))
            if method == "ent":
                a, b, c = [audits[f"{prefix}-{name}"] for name in ("base", "one", "two")]
                require(a > 0 and b > 0 and c == 0, "unexpected issuer audits")
                stripped = median([changed[0]["wall_ms"] - b, changed[1]["wall_ms"]])
                delta = stripped - summary["median_change_ms"]["lean"]
                sensitivity.append(cells(label, seconds(a), seconds(b),
                                         f"{stripped / 1000:.4f}", f"{delta / 1000:+.4f}"))
    return ["\n".join(t) for t in (pairs, sensitivity, split, edits)] + [integration((HERE / "integration.txt").read_bytes())]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    blocks = tables(json.loads((HERE / "trials.json").read_bytes()))
    if parser.parse_args().check:
        page = (HERE / "EFFORT.md").read_text()
        for block in blocks:
            require(page.count(block + "\n\n") == 1, "different effort table")
    print("\n\n".join(blocks))
