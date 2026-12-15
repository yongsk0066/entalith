"""Suggest a candidate .ent file for an affine goal. This is an untrusted producer."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from goals import GOAL_LIMIT, RECORD_LIMIT, decode, observation
from replay import PLAN_LIMIT, bounded_read
from repair.producer import solve


def propose(obj: dict) -> str:
    observation(obj)  # Shape and bounds only. The driver independently verifies the candidate.
    answer, epoch = obj["answer"], obj["epoch"]
    lines = ["module Proposed;", "import affine;", f"contract status = unique bits {answer} at {epoch};"]
    evidence = []
    inhabited = False
    for i, b in enumerate(obj["branches"]):
        word, mix = solve(b, answer)
        lines.append(f"branch b{i} id {b['id']} inputs {b['inputs']} {{")
        for rule, rows, op, constants in [("equation", "equations", "=", "rhs"),
                                           ("project", "project", "xor", "offset"),
                                           ("observe", "observe", "xor", "bias")]:
            lines.extend(f"  {rule} {row} {op} {bit};"
                         for row, bit in zip(b[rows], b[constants], strict=True))
        lines.append("}")
        if word is None:
            evidence.extend([f"certificate c{i} for b{i} at {epoch} impossible {{",
                             f"  mix {mix[0]};", "}"])
            continue
        inhabited = True
        evidence.extend([f"certificate c{i} for b{i} at {epoch} observes {answer} {{",
                         f"  witness {word};", *(f"  mix {row};" for row in mix), "}"])
    if not inhabited:
        raise ValueError("no feasible branch")
    lines.extend(evidence)
    lines.extend(["compose result using agree over branches;", "conclude result;"])
    source = "\n".join(lines) + "\n"
    if len(lines) > RECORD_LIMIT or len(source) > PLAN_LIMIT:
        raise ValueError("candidate exceeds the language limits")
    return source


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("goal", type=Path)
    args = p.parse_args()
    try:
        print(propose(decode(bounded_read(args.goal, "goal", GOAL_LIMIT))), end="")
    except (ValueError, OSError) as error:
        p.exit(3, f"No candidate. {error}\n")


if __name__ == "__main__":
    main()
