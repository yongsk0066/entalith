"""Check a paired study and reproduce the published project tables."""
from __future__ import annotations

import argparse
from itertools import pairwise
from math import ceil
from pathlib import Path
import re
from statistics import median
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure
from measure import (ARMS, BATCH, HERE, INTERNAL, ORDER, Review, baseline, canonical, digest,
                     materialize, require, rotation)
from goals import OBSERVATION, decode

PAIRS = [
    ("fresh", "session"), ("session", "previous"),
    ("inline", "declarations"), ("declarations", "terms"), ("inline", "terms"),
    ("batch-inline", "batch-declarations"), ("batch-declarations", "batch-terms"),
    ("batch-inline", "batch-terms"), ("terms", "batch-terms"),
]


def natural(n):
    return type(n) is int and n > 0


def validate_header(meta, review, rounds, replay):
    expected = dict(format=measure.SCHEMA, review=review.identity, lean=review.lock["lean_commit"],
                    protocol=digest((HERE / "PROTOCOL.md").read_bytes()), rounds=rounds)
    require(canonical({k: meta[k] for k in expected}) == canonical(expected), "study or protocol changed")
    require(meta["os"] in ("Darwin", "Linux") and meta["arch"] and meta["python"], "host")
    recorded = meta["cases"]
    require(list(recorded) == list(ORDER) and recorded["original"] == recorded["restore"], "edit order")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        for edit in materialize(home / "edits"):
            item = edit.read()
            data = recorded[edit.label]
            success = edit.label != "stale"
            require((data["selection"], data["project"]) == (item.selected.identity, item.project.identity),
                    edit.label)
            keys = {"selection", "project", "report", "code"} | ({"packet", "size"} if success else set())
            require(data.keys() == keys and type(data["code"]) is int and data["code"] == int(not success),
                    edit.label)
            for field in keys - {"code", "size"}:
                require(re.fullmatch("[0-9a-f]{64}", data[field]), field)
            if success:
                require(natural(data["size"]), "packet length")
        if replay:
            require(canonical(baseline(home)) == canonical(recorded), "fresh reports or packets differ")


def expectations(meta, review):
    matrix = decode((HERE / "changes.json").read_bytes())
    require(matrix["review"] == review.identity and not matrix["missed"] and not matrix["excess_invalidation"],
            "change matrix")
    by_name = {row["edit"]: row for row in matrix["edits"]}
    results = {}
    for name in ORDER:
        control = by_name["original" if name in {"format", "restore"} else name]
        row = meta["cases"][name]
        if name != "format":
            require(row.get("packet") == control.get("packet_sha256") and
                    row.get("size") == control.get("packet_bytes"), name)
        results[name] = control
    return results


def trace(arm, controls, count):
    rows = []
    for i, (edit, control) in enumerate(controls.items()):
        sharing = arm.removeprefix("batch-")
        kernel = control["kernel"]
        if sharing in ("recipient", "inline"):
            kernel = None
        elif sharing == "declarations":
            kernel = dict(kernel, proofs=0, references=0)
        modules = None
        if arm in ("session", "previous"):
            modules = [0, count] if i else [count, 0]
        recipes = control["recipes"] if arm == "previous" and i else []
        rows.append(dict(edit=edit, modules=modules, recipes=recipes, kernel=kernel))
        if arm == "recipient":
            break
    return rows


def validate_rows(rows, review, controls, rounds):
    profile = review.profiles.select("observation", OBSERVATION)
    count = len(review.resolve(profile.driver(project=True), profile.library)) - 1
    wanted = {arm: trace(arm, controls, count) for arm in ARMS}
    grouped = {arm: [] for arm in ARMS}
    order = [(i+1, arm) for i in range(rounds) for arm in rotation(i)]
    fields = {"arm", "round", "cumulative_us", "preparation_us", "total_us", "trace",
              "self_maxrss", "children_maxrss"}
    for (i, arm), row in zip(order, rows, strict=True):
        require(row.keys() == fields and (row["round"], row["arm"]) == (i, arm), (i, arm))
        require(canonical(row["trace"]) == canonical(wanted[arm]), (arm, "work"))
        ticks, prep = row["cumulative_us"], row["preparation_us"]
        runs = len(ORDER) if arm in INTERNAL else int(arm in BATCH)
        require(len(ticks) == len(wanted[arm]) and len(prep) == runs, (arm, "coverage"))
        require(all(natural(v) for v in [*ticks, *prep, row["round"], row["total_us"],
                                         row["self_maxrss"], row["children_maxrss"]]), "measurements")
        require(all(a < b for a, b in pairwise(ticks)) and ticks[-1] <= row["total_us"], "clock")
        require(all(p <= ticks[j] - (ticks[j-1] if j else 0) for j, p in enumerate(prep)), "preparation")
        grouped[arm].append(row)
    return grouped


def summary(values, scale=1000000):
    tail = sorted(values)[ceil(len(values) * .95)-1]
    return f"{median(values)/scale:.2f} / {tail/scale:.2f}"


def totals(grouped, system):
    scale = 2**20 if system == "Darwin" else 2**10
    yield "| Path | Total s | Prepare s | Parent MiB | Children MiB |"
    yield "| --- | ---: | ---: | ---: | ---: |"
    for arm, rows in grouped.items():
        def col(key, divisor, rows=rows):
            return summary([r[key] for r in rows], divisor)
        prep = summary([sum(r["preparation_us"]) for r in rows]) if rows[0]["preparation_us"] else "included"
        yield (f"| {arm} | {col('total_us', 1e6)} | {prep} | "
               f"{col('self_maxrss', scale)} | {col('children_maxrss', scale)} |")


def cumulative(grouped):
    yield "| Path | " + " | ".join(ORDER) + " |"
    yield "| --- |" + " ---: |"*len(ORDER)
    for arm, rows in grouped.items():
        if arm == "recipient":
            continue
        ticks = zip(*(r["cumulative_us"] for r in rows), strict=True)
        yield f"| {arm} | " + " | ".join(summary(times) for times in ticks) + " |"


def comparisons(grouped):
    yield "| Baseline | Candidate | Faster pairs | Paired saving s | Median ratio | Meets rule |"
    yield "| --- | --- | ---: | ---: | ---: | --- |"
    for before, after in PAIRS:
        pairs = [(a["total_us"], b["total_us"]) for a, b in zip(grouped[before], grouped[after], strict=True)]
        saved = [a-b for a, b in pairs]
        speedup = median(a/b for a, b in pairs)
        wins = sum(s > 0 for s in saved)
        meets = "yes" if wins >= 4 and median(saved) > 0 else "no"
        yield (f"| {before} | {after} | {wins}/5 | {median(saved)/1e6:+.3f} | "
               f"{speedup:.3f}× | {meets} |")


def read(file, replay=False, trial=False):
    meta, *rows = map(decode, file.read_bytes().splitlines())
    review = Review.load()
    rounds = 1 if trial else 5
    validate_header(meta, review, rounds, replay)
    controls = expectations(meta, review)
    return meta, validate_rows(rows, review, controls, rounds)


def main(args):
    meta, groups = read(args.record, args.replay, args.trial)
    if args.trial:
        require(not args.check, "trial cannot support a published ranking")
        print("All paths and all handoffs agree in the trial.")
        return
    for table in (totals(groups, meta["os"]), cumulative(groups), comparisons(groups)):
        result = "\n".join(table)
        if args.check:
            require((HERE / "README.md").read_text().count(result) == 1, "stale project table")
        print(result + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=HERE / "performance.jsonl")
    parser.add_argument("--check", action="store_true", help="check the published tables")
    parser.add_argument("--replay", action="store_true", help="rebuild all seven reports and six packets")
    parser.add_argument("--trial", action="store_true", help="validate one round without rankings")
    main(parser.parse_args())
