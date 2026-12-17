"""Eight pairs of fresh covered-reader issuances against two independent reviews."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import tomllib

ROOT = Path(__file__).resolve().parents[2]
OLD = "4b623fd4a72630f4906178bfc7d2cda01887fd95b4706c665bb52f578499cb88"
SOURCE = Path("contracts/covered.ent")
LOCK = Path("review/inputs.toml")
ORDER = (0, 1, 1, 0, 0, 1, 1, 0)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check(folder):
    lock = tomllib.loads((folder / LOCK).read_text())
    local = lock["local"]
    for name, expected in local.items():
        require(digest(folder / name) == expected, name)
    # This registered example uses the aggregate driver and its selected goal.
    seen = set()

    def visit(module):
        if module in seen or module.split(".")[0] in ("Init", "Lean", "Std"):
            return
        seen.add(module)
        key = module.replace(".", "/") + ".lean"
        require(key in local, key)
        for line in (folder / key).read_text().splitlines():
            if line.startswith("import "):
                visit(line[7:].strip())

    visit("language.Main")
    imports = len(seen)
    selected = tomllib.loads((folder / "review/challenges.toml").read_text())
    visit(selected["reader17"]["module"])
    return dict(review=digest(folder / LOCK), driver=imports, total=len(seen),
                source=digest(folder / SOURCE), lean=lock["lean_commit"])


def trial(folder, expected):
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "issued.vproof"
        command = [sys.executable, "-ISB", folder / "bin/entalith", "verify", folder / SOURCE,
                   "--json", "--expect", "reader17", "--bundle", bundle]
        start = perf_counter_ns()
        result = subprocess.run(command, cwd=tmp, capture_output=True, stdin=subprocess.DEVNULL, timeout=420)
        elapsed = perf_counter_ns() - start
        require(result.returncode == 0, result.stderr[-500:])
        report = json.loads(result.stdout)
        require(report["approved"] and report["review_sha256"] == expected["review"]
                and report["source_sha256"] == expected["source"]
                and report["bundle_sha256"] == digest(bundle), "different bindings")
        return dict(ns=elapsed, packet=digest(bundle), size=bundle.stat().st_size), report


def summary(pairs):
    require(tuple(p["first"] for p in pairs) == ORDER, "order or missing pair")
    def seconds(which):
        return [p["trials"][which]["ns"] * 1e-9 for p in pairs]
    old, new = seconds(0), seconds(1)
    ratios = [b / a for a, b in zip(old, new, strict=True)]
    by_order = [median(t for i, t in zip(ORDER, ratios, strict=True) if k == i) for k in (0, 1)]
    return dict(old=median(old), current=median(new), ratio=median(ratios),
                by_order=by_order, slower=sum(t > 1 for t in ratios))


def run(earlier, output):
    locations = (earlier, ROOT)
    builds = list(map(check, locations))
    old, new = builds
    require(old["review"] == OLD != new["review"] and old["source"] == new["source"]
            and old["lean"] == new["lean"], "expected 0.8.0 and a different compatible review")
    meta = dict(format="entalith.fresh-study/1", builds=builds, os=platform.system(),
                arch=platform.machine(), python=platform.python_version())
    standard, pairs = {}, []
    with output.open("x") as stream:
        print(json.dumps(meta), file=stream, flush=True)
        for i, first in enumerate(ORDER):
            load = list(os.getloadavg())
            issued = [None, None]
            for k in (first, 1-first):
                issued[k], report = trial(locations[k], builds[k])
                require(standard.setdefault(k, report) == report, "inconsistent run")
            a, b = standard[0], standard[1]
            require(a.keys() == b.keys() and {k for k in a if a[k] != b[k]}
                    == {"inputs_sha256", "review_sha256", "bundle_sha256"}, "different judgment")
            pair = dict(first=first, load=load, trials=issued)
            print(json.dumps(pair), file=stream, flush=True)
            pairs.append(pair)
            print(i + 1, first, [item["ns"] * 1e-9 for item in issued], flush=True)
    require(builds == list(map(check, locations)), "changed releases")
    return summary(pairs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("earlier", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    print(run(args.earlier.resolve(), args.output))
