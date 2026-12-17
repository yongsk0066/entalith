"""Check all three project routes against the earlier inline replay before comparing costs."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from project_runs import ORDER, ORDERS, canonical, decode, digest, reference, require, study, workload


def number(n):
    return type(n) is int and n > 0


def series(row, arm, expected, unit):
    require(set(row) == {"arm", "round", "child_cpu_us", "child_maxrss", "events"}
            and row["arm"] == arm and number(row["child_cpu_us"]) and number(row["child_maxrss"]), arm)
    end, cumulative, times = 0, {}, Counter()
    for event, record in zip(row["events"], expected, strict=True):
        require(set(event) == {"record", "start", "end"} and canonical(event["record"]) == canonical(record),
                ("unexpected work or decision", arm, record["step"], record.get("edit")))
        a, b = event["start"], event["end"]
        require(type(a) is int and type(b) is int and end <= a < b, "invalid clock")
        times["gap"] += a - end
        end = b
        if record["step"] == "prepare":
            times[record["role"] + "_setup"] += b - a
        else:
            name, step = record["edit"], record["step"]
            if name == "original" and step == "audit":
                first = b - a
            times[step] += b - a
            cumulative[name] = b
    require(sum(times.values()) == end and tuple(cumulative) == ORDER, "missing cost")
    return dict(times, total=end, receipt=first, cold=first+times["reader_setup"],
                prefix=list(cumulative.values()), cpu=row["child_cpu_us"]*1000,
                mib=row["child_maxrss"]/unit)


def validate(lines, *, inventory=None):
    meta, *rows = map(decode, lines)
    for row in (meta, *rows):
        require(row.pop("id") == digest(canonical(row)), "record digest")
    host = meta.pop("os")
    expected = study()
    if inventory is not None:
        # The analyst selects a historical revision separately from the raw clocks.
        require(len(inventory) == 64 and all(x in "0123456789abcdef" for x in inventory), "inventory digest")
        expected["host"] = inventory
    require(host in ("Darwin", "Linux") and meta.pop("arch") and meta.pop("python") and meta == expected,
            "different study")
    cases, controls = reference()
    unit = 1024 ** 2 if host == "Darwin" else 1024
    result = {arm: [] for arm in "ABC"}
    schedule = ((i, arm) for i, order in enumerate(ORDERS, 1) for arm in order)
    for (i, arm), row in zip(schedule, rows, strict=True):
        require(number(row["round"]) and row["round"] == i, "different order")
        expected = workload(cases, controls, arm)
        result[arm].append(series(row, arm, expected, unit))
    return result


def savings(left, right):
    diffs = [a["total"] - b["total"] for a, b in zip(left, right, strict=True)]
    wins = sum(x > 0 for x in diffs)
    return diffs, wins, wins >= 5 and median(diffs) > 0 and sum(diffs) > 0


def display(results):
    def seconds(numbers):
        return [round(x / 1e9, 3) for x in numbers]

    for arm, runs in results.items():
        print(arm, "seconds per round except MiB, then median and maximum")
        for field in ("author_setup", "reader_setup", "issue", "deliver", "audit", "gap", "total",
                      "receipt", "cold", "cpu", "mib"):
            values = [row.get(field, 0) for row in runs]
            stats = [*values, median(values), max(values)]
            print(field, [round(x, 1) for x in stats] if field == "mib" else seconds(stats))
    for a, b in ("AB", "BC", "AC"):
        diff, wins, passed = savings(results[a], results[b])
        print(a, "minus", b, "seconds at each prefix", ORDER)
        for left, right in zip(results[a], results[b], strict=True):
            print(seconds(x-y for x, y in zip(left["prefix"], right["prefix"], strict=True)))
        print("median and total", seconds([median(diff), sum(diff)]), "wins", wins, "faster path", passed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--inventory", help="independent SHA-256 of the preparation inventory at measurement")
    args = parser.parse_args()
    display(validate(args.file.read_bytes().splitlines(), inventory=args.inventory))
