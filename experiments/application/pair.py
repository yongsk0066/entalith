"""Check two supplied assignments. No search, inference or certificate production."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from goals import OBSERVATION, Goal, decode, fields


def apply(rows, offset, value):
    def bit(row, initial):
        return str((int(initial) + sum(int(a) * int(b)
                                     for a, b in zip(row, value, strict=True))) % 2)

    return "".join(bit(row, b) for row, b in zip(rows, offset, strict=True))


def read(branches, candidate):
    fields(candidate, {"id", "bits"}, "assignment")
    value, key = candidate["bits"], candidate["id"]
    if type(key) is not int or key not in branches:
        raise ValueError("unknown branch")
    branch = branches[key]
    if type(value) is not str or len(value) != branch["inputs"] or set(value) - set("01"):
        raise ValueError("invalid assignment")
    rhs = branch["rhs"]
    if apply(branch["equations"], "0" * len(rhs), value) != rhs:
        raise ValueError("assignment does not satisfy the selected equations")
    projected = apply(branch["project"], branch["offset"], value)
    return apply(branch["observe"], branch["bias"], projected)


def compare(goal: Goal, data):
    target = goal.description
    if target["format"] != OBSERVATION:
        raise ValueError("expected an observation goal")
    fields(data, {"left", "right"}, "counterexample")
    branches = {branch["id"]: branch for branch in target["branches"]}
    left, right = (read(branches, data[k]) for k in ("left", "right"))
    if left == right:
        raise ValueError("both assignments give the same public reading")
    return left, right


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="two assignments in JSON")
    parser.add_argument("--expect", type=Path, required=True)
    args = parser.parse_args()
    try:
        goal = Goal.from_file(args.expect.read_bytes())
        left, right = compare(goal, decode(args.pair.read_bytes()))
    except ValueError as exc:
        print(f"Invalid counterexample. {exc}", file=sys.stderr)
        return 1
    print(f"CONFLICT {left} and {right} at {goal.identity}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
