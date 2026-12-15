"""Render the precision and work tables from the recorded replay."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
MODES = {"complete": "Complete", "direct": "Direct", "symmetric": "Symmetric", "directed": "Directed"}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def tables(data):
    n, yes, group = data["tests"], data["truth"], data["batch"]
    require(n == 225 and yes == data["exact_upper"] == 144 and group == 15, "control counts")
    require(set(data["routes"]) == set(MODES), "proof routes")
    require(data["engine"] == {"pairs": 65536, "calibrated": 586756, "differences": 32768,
                               "sharp": 32512}, "engine")
    outcomes = ["| Route | Correct | False | Open | Rejected | Invalid | Lost of 144 |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
    costs = ["| Route | Source bytes | Charges | Median packet bytes | Median batch seconds | Median fresh CLI seconds |",
             "| --- | --- | --- | --- | --- | --- |"]
    timing = data["measurement"]
    require(set(timing["seconds"]) == set(MODES) and timing["setup_seconds"] > 0, "timing")
    for key, label in MODES.items():
        row = data["routes"][key]
        counts = [row[k] for k in ("correct", "false", "open", "rejected", "unsupported")]
        require(all(type(a) is int and a >= 0 for a in counts) and sum(counts) == n, key)
        require(row["missed"] == yes-row["correct"] and row["false"] == row["unsupported"] == 0, key)
        require(re.fullmatch("[a-f0-9]{64}", row["records_sha256"]), "missing report digest")
        times = timing["seconds"][key]
        require(len(times)*group == n and all(math.isfinite(t) and t > 0 for t in times), key)
        lost = f"{row['missed']} ({row['missed']/yes:.1%})"
        outcomes.append("| " + " | ".join([label, *map(str, counts), lost]) + " |")
        lo, hi = row["source_bytes"]
        size = str(lo) if lo == hi else f"{lo}–{hi}"
        require(row["credits"] == {"complete": 6, "direct": None, "symmetric": 4, "directed": 4}[key], key)
        charges = row["credits"] if key != "direct" else "No schedule"
        fresh = timing["fresh"][key]
        require(len(fresh) == 4 and all(math.isfinite(t) and t > 0 for t in fresh), "CLI times")
        packet = data["packets"][key]
        require(re.fullmatch("[a-f0-9]{64}", packet["sha256"]) and packet["bytes"] > 0, "CLI packet")
        costs.append(f"| {label} | {size} | {charges} | {row['median_packet']:,} "
                     f"| {median(times):.3f} | {median(fresh):.3f} |")
    return "\n".join(outcomes), "\n".join(costs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "results.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.data.read_bytes())
    if args.check:
        digest = sha256((HERE.parents[1] / "review/inputs.toml").read_bytes()).hexdigest()
        require(data["review"] == digest, "different review")
        article = (HERE / "README.md").read_text()
    outcomes, costs = tables(data)
    if args.check:
        for table in (outcomes, costs):
            header = table.splitlines()[0]
            require(article.count(header) == 1 and article.count(table) == 1,
                    "duplicate or stale precision or work table")
    print(outcomes, costs, sep="\n\n")
