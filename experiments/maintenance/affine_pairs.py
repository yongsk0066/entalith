"""Exhaust all two-input, two-equation, two-output binary affine systems."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from repair import change, transport

# The oracle uses integers and complete tables. Each of two row masks
# occupies two bits. The last two bits are the constant term.
WORDS = range(4)
LINEAR = range(16)
AFFINE = range(64)


def apply(fn, x):
    first = (fn & x).bit_count() % 2
    second = ((fn >> 2) & x).bit_count() % 2
    return (first | (second << 1)) ^ (fn >> 4)


def word(x):
    return f"{x & 3:02b}"[::-1]


def rows(fn):
    return [word(fn), word(fn >> 2)]


def code(matrix, shift="00"):
    return int(("".join(matrix) + shift)[::-1], 2)


VALUE = [tuple(apply(f, x) for x in WORDS) for f in AFFINE]
COMPOSE = [[tuple(VALUE[f][y] for y in VALUE[g]) for g in AFFINE] for f in AFFINE]


def systems():
    by_answer = defaultdict(list)
    for a, f in product(AFFINE, repeat=2):
        live = {x for x in WORDS if VALUE[a][x] == 0}
        answers = {VALUE[f][x] for x in live}
        if len(answers) != 1:
            continue
        model = dict(id=0, inputs=2, equations=rows(a), rhs=word(a >> 4),
                     project=rows(f), offset=word(f >> 4), observe=rows(9), bias="00")
        # Compare every possible (A(Dx+z)+b, F(Dx+z)+u) on the old
        # side with every (C(A'x+b'), F'x+u') on the new side.
        left = [(COMPOSE[a][d], COMPOSE[f][d]) for d in AFFINE]
        right = [(COMPOSE[c][a], VALUE[f]) for c in LINEAR]
        by_answer[answers.pop()].append((model, live, set(VALUE[f]), left, right))
    return by_answer


def category(before, after):
    if before == after:
        return "equal"
    if before < after:
        return "extension"
    if after < before:
        return "restriction"
    return "overlap" if before & after else "disjoint"


def require(ok, context):
    if not ok:
        raise ValueError(context)


def study():
    require(len(set(VALUE)) == 64 and VALUE[9] == tuple(WORDS), "function encoding")
    groups = systems()
    require({k: len(v) for k, v in groups.items()} == dict.fromkeys(WORDS, 457), "family")
    counts = defaultdict(Counter)
    for systems_with_answer in groups.values():
        for old, xs, previous_range, left, _ in systems_with_answer:
            all_maps, linear = set(left), set(left[:16])
            for new, ys, current_range, _, right in systems_with_answer:
                context = old, new
                domain = category(xs, ys)
                result = change.relation(old, new)
                require(result["domain"] == domain and
                        result["reading"] == ("equal" if xs & ys else "no common input"), context)
                possible = not all_maps.isdisjoint(right)
                plain = not linear.isdisjoint(right)
                require(possible == (current_range <= previous_range), context)
                try:
                    d, c, z = transport.solve_map(old, new)
                except transport.RangeGap as gap:
                    # Read the reported input, output and parity with the integer oracle.
                    probe, value, mix = (int(s[::-1], 2) for s in (gap.word, gap.value, gap.mix))
                    require(not possible and right[0][1][probe] == value and
                            all(apply(mix, v) == gap.parity for v in previous_range) and
                            apply(mix, value) != gap.parity, context)
                    outcome = "none"
                else:
                    require(possible and (z == "00") == plain and left[code(d, z)] == right[code(c)], context)
                    outcome = "linear" if plain else "shift"
                counts[domain][outcome] += 1
    total = sum(counts.values(), Counter())
    require(sum(total.values()) == 835396, "missing ordered pairs")
    out = ["| Feasible sets | Linear | Need a shift | No substitution | Pairs |",
           "| --- | ---: | ---: | ---: | ---: |"]
    for k, row in [*sorted(counts.items()), ("Total", total)]:
        out.append(f"| {k} | {row['linear']:,} | {row['shift']:,} | {row['none']:,} | {sum(row.values()):,} |")
    return "\n".join(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = study()
    if args.check:
        require(result in (ROOT / "docs/VALIDATION.md").read_text(), "update two-bit comparison")
    print(result)
