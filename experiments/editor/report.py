"""Recompute both published timing tables from portable observations."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
INTERVALS = {
    "first_diagnostic": "First reader diagnostic",
    "repair_to_clear_and_hover": "Repair to clear diagnostics and fresh hover",
    "symbols_and_hover_during_verify": "Symbols and hover during verification",
    "replacement_to_fresh_hover": "Image change to fresh hover",
    "covered": "Verify repaired reader",
    "checksum": "Verify repaired checksum witness",
    "verify": "Reject changed return",
    "supplied": "Audit trace against a local image",
    "cancel_and_reap": "Cancel and finish worker cleanup",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def interval(values, count):
    require(len(values) == count and all(type(n) in (float, int) and math.isfinite(n) and n >= 0
                                         for n in values), "missing or invalid duration")
    return f"{median(values):,.1f} ({min(values):,.1f}–{max(values):,.1f})"


def clients(data):
    pairs, session = data["pairs"], data["per_session"]
    require(type(pairs) is int and pairs > 0, "invalid pair count")
    outcomes = session["outcomes"]
    require(session["identical_reports"] == len(outcomes) == 16
            and outcomes["covered"] == outcomes["recovered"] == "ACCEPTED"
            and outcomes["reader-audit"] == outcomes["checksum-audit"] == "AUDITED"
            and all(session["locations"].get(case) == [2, 1, 17] for case in ("Original", "Bank"))
            and session["stale_approvals"] == 0
            and session["late"] == ["cancel", "worker", "reopen", "undo"], "incomplete client controls")
    columns = []
    for editor, label in [("neovim", "Neovim"), ("vscode", "VS Code")]:
        version = data["clients"][editor]["version"]
        columns.append(f"{label} {version} (ms)")
    rows = [f"| Interval | {columns[0]} | {columns[1]} |", "| --- | ---: | ---: |"]
    for key, description in INTERVALS.items():
        cells = [interval(data["durations_ms"][e][key], pairs) for e in ("neovim", "vscode")]
        rows.append(f"| {description} | {cells[0]} | {cells[1]} |")
    return "\n".join(rows)


def warm(data):
    require(data["unit"] == "us", "expected integer microseconds")
    rows = ["| Source bytes | Operation | Median (ms) | p95 (ms) | Maximum (ms) |",
            "| ---: | --- | ---: | ---: | ---: |"]
    for size, key, label in [
        (324, "edit_and_symbols", "Edit paused reader and request symbols"),
        (816, "edit_and_symbols", "Edit recovery and request symbols"),
        (816, "documentSymbol", "Symbols only"),
        (816, "hover", "Hover"),
        (816, "definition", "Definition"),
        (816, "completion", "Completion"),
        (16384, "edit_and_symbols", "Edit padded recovery and request symbols"),
        (16385, "edit_and_symbols", "Reject oversized document and return no symbols"),
    ]:
        values = sorted(v for s in data["samples"] for v in s[str(size)][key])
        require(values and all(type(v) is int and v >= 0 for v in values), "invalid warm sample")
        cells = [f"{values[math.ceil(p*len(values)/100)-1]/1000:.3f}" for p in (50, 95, 100)]
        rows.append(f"| {size:,} | {label} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--series", type=Path, default=HERE / "results.json")
    p.add_argument("--warm", type=Path, default=HERE / "warm.json")
    p.add_argument("--check", action="store_true", help="compare with the published study")
    args = p.parse_args()
    data, samples = (json.loads(path.read_bytes()) for path in (args.series, args.warm))
    require(re.fullmatch("[0-9a-f]{64}", samples["review"])
            and data["per_session"]["review"] == samples["review"], "invalid or different reviews")
    tables = [clients(data), warm(samples)]
    if args.check:
        lock = HERE.parents[1] / "review/inputs.toml"
        require(samples["review"] == hashlib.sha256(lock.read_bytes()).hexdigest(),
                "published measurements belong to a different review")
        page = (HERE / "README.md").read_text(encoding="utf-8")
        require(data["pairs"] == 5 and len(samples["samples"]) == 5, "different study size")
        for run in samples["samples"]:
            groups = [v for group in run.values() for v in group.values()]
            require(len(groups) == 12 and all(len(v) == 100 and all(type(t) is int and t >= 0 for t in v)
                                              for v in groups), "incomplete warm run")
        for timings in data["durations_ms"].values():
            for values in timings.values():
                interval(values, data["pairs"])
        for table in tables:
            require(page.count(table) == 1, "timing table differs from the published observations")
        print("Both editor timing tables match their recorded samples")
    else:
        print("\n\n".join(tables))


if __name__ == "__main__":
    main()
