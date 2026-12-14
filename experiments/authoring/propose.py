"""Suggest a candidate .ent file for an affine goal. This is an untrusted producer."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from goals import GOAL_LIMIT, RECORD_LIMIT, decode, observation
from replay import PLAN_LIMIT, bounded_read


def solve(branch: dict, answer: str) -> tuple[str | None, list[str]]:
    """Return an assignment and factors, or no assignment and one refutation."""
    # Use the leftmost printed bit as the high bit throughout this producer.
    # Each pivot retains a mask of the equations XORed to obtain it.
    pivots = {}
    width = len(branch["equations"])

    def reduce_row(mask, bit, combination):
        while mask:
            pivot = 1 << (mask.bit_length() - 1)
            if pivot not in pivots:
                break
            row, rhs, used = pivots[pivot]
            mask ^= row
            bit ^= rhs
            combination ^= used
        return mask, bit, combination

    for i, (row, rhs) in enumerate(zip(branch["equations"], branch["rhs"], strict=True)):
        equation = reduce_row(int(row, 2), int(rhs), 1 << (width - 1 - i))
        mask, bit, _ = equation
        if mask:
            pivots[1 << (mask.bit_length() - 1)] = equation
        elif bit:
            return None, [format(equation[2], f"0{width}b")]

    value = 0
    for pivot in sorted(pivots):
        mask, bit, _ = pivots[pivot]
        if (mask & value).bit_count() % 2 != bit:
            value |= pivot

    mix = []
    for i, row in enumerate(branch["observe"]):
        mask = 0
        bit = int(branch["bias"][i])
        for pick, project, offset in zip(row, branch["project"], branch["offset"], strict=True):
            if pick == "1":
                mask ^= int(project, 2)
                bit ^= int(offset)
        residual, result, combination = reduce_row(mask, bit, 0)
        if residual or result != int(answer[i]):
            raise ValueError(f"no proposed certificate for branch {branch['id']}, output {i}")
        mix.append(format(combination, f"0{width}b"))
    return format(value, f"0{branch['inputs']}b"), mix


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
