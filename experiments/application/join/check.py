"""Compare the storage premise with Rust on the full declared domain."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from records import CASES, read


def ensure(condition, why):
    if not condition:
        raise AssertionError(why)


def source(path):
    return json.loads(path.read_bytes())


def observe(goal, value):
    # Evaluate wire-format text directly. No verifier or inference imports.
    [branch] = goal["branches"]

    def apply(rows, offset, x):
        return sum(((sum((x >> j) & 1 for j, flag in enumerate(row) if flag == "1") +
                     int(bias)) % 2) << i for i, (row, bias) in enumerate(zip(rows, offset, strict=True)))

    passes = apply(branch["equations"], branch["rhs"], value) == 0
    projected = apply(branch["project"], branch["offset"], value)
    return passes, apply(branch["observe"], branch["bias"], projected)


def study(stage, expected):
    goal = source(stage / "goal.json")
    ensure(goal["branches"][0]["inputs"] == 12 and goal["answer"] == "1000", "different question")
    callers = source(HERE.parents[1] / "callers/results.json")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        for src in (HERE / "probe.rs", stage / "store.rs"):
            shutil.copyfile(src, out / src.name)
        subprocess.run(["rustc", "+1.100.0", "--edition=2021", "-Dwarnings", "probe.rs"],
                       check=True, cwd=out, timeout=120)
        results = {}
        for i, name in enumerate(("captured", "negative")):
            record = source(HERE / f"{name}.json")
            actual = callers["chart"][i]
            ensure(record == dict(revision=callers["commit"], chart=actual), "different caller")
            words = bytes.fromhex(actual["codewords"])
            suffix = bytes.fromhex(actual["payload"])[-1] % 16
            ensure(len(words) == 44 and words[16] >> 4 == suffix, "layout mismatch")
            values = subprocess.check_output([out / "probe"], input=words, timeout=30)
            observed, table = values[:2], values[2:]
            ensure(len(table) == 8192 and table == expected, "different measured rows")
            index = sum((words[j] >> 4) << (4*k) for k, j in enumerate((16, 13, 14)))
            ensure(table[index*2:index*2+2] == observed, "missing actual return")
            assignments = []
            for x in range(4096):
                same, result = observe(goal, x)
                if name == "captured":
                    ensure(same == (table[x*2:x*2+2] == observed), f"premise differs at {x}")
                    ensure(result == x % 16, f"different view at {x}")
                if table[x*2:x*2+2] == observed:
                    assignments.append(x)
            if name == "negative":
                ensure(not observe(goal, index)[0] and suffix != 1, "control unexpectedly matches")
            results[name] = dict(output=observed.hex(), table=sha256(table).hexdigest(), suffix=suffix,
                                 compatible=len(assignments), possible=sorted({x % 16 for x in assignments}))
        return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    tables, _ = read("join")
    details = {name: study(HERE / name, tables[name]) for name in CASES}
    if args.out:
        with args.out.open("x") as dest:
            json.dump(details, dest, indent=2, sort_keys=True)
            dest.write("\n")
    else:
        ensure(details == source(HERE / "observations.json"), "storage measurement changed")
    print("Two actual returns and 4,096 triples per call under each of three storage functions")


if __name__ == "__main__":
    main()
