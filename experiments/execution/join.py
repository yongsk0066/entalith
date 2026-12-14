"""Replay explicit and shared derivations at the same closed goal."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from replay import Review, Workspace, call


def exclusions(n):
    # Test every proposed exclusion between the two extreme results.
    # The final query observes only the integer, unlike the general theorem.
    steps = range(1, n + 1)
    direct = {sum(sign*i for sign, i in zip(path, steps, strict=True))
              for path in product([-1, 1], repeat=n)}
    exact = {0}
    for i in steps:
        exact = {total + sign*i for total in exact for sign in (-1, 1)}
    if direct != exact:
        raise ValueError("an exact join lost a result")
    interval = set(range(-sum(steps), sum(steps)+1))
    return {"queries": len(interval), "reachable": len(exact),
            "exact_lost": len(exact - direct), "interval_lost": len(interval - direct)}


def samples(times):
    with TemporaryDirectory() as d:
        tmp = Path(d)
        ws = Workspace(Review.load(), tmp)
        ws.stage("audit.Kernel")
        ws.stage("library.Join")
        path = HERE.relative_to(ROOT)
        (tmp / path).mkdir(parents=True)
        for name in ("Branch.lean", "Bench.lean"):
            (tmp / path / name).write_bytes((HERE / name).read_bytes())
        run = [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true"]
        call([*run, "-o", path / "Branch.olean", path / "Branch.lean"], tmp, ws.env)
        raw = call([*run, "--run", path / "Bench.lean", str(times)], tmp, ws.env, timeout=300)
    return [json.loads(line) for line in raw.splitlines()]


def aggregate(rows, repetitions):
    result = []
    for n in (1, 2, 4, 8, 10):
        row = {"n": n, **exclusions(n)}
        for route in ("direct", "join"):
            group = [r for r in rows if r["n"] == n and r["route"] == route]
            if len(group) != repetitions:
                raise ValueError("missing replay")
            static = {k: v for k, v in group[0].items() if k not in ("n", "route") and not k.endswith("_ns")}
            if any(r[k] != v for r in group for k, v in static.items()):
                raise ValueError("structural count changed")
            times = [[r["replay_ns"], r["root_ns"]] for r in group]
            row[route] = dict(static, samples_ns=times, median_ns=median(sum(t) for t in times))
        result.append(row)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="replay once and compare structural counts")
    args = p.parse_args()
    repetitions = 1 if args.check else 7
    rows = aggregate(samples(repetitions), repetitions)
    if args.check:
        expected = json.loads((HERE / "join.json").read_bytes())
        for group in (rows, expected):
            for row in group:
                for key in ("direct", "join"):
                    values = row[key].pop("samples_ns")
                    if (len(values) != (1 if group is rows else 7)
                            or row[key].pop("median_ns") != median(sum(t) for t in values)):
                        raise ValueError("incorrect median")
        if rows != expected:
            raise ValueError("join measurements changed")
        print("exact join and direct expansion agreed at five depths")
    else:
        print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
