"""Exact design arithmetic for the proposed human study. There are no human data."""
from collections import Counter
from fractions import Fraction
from itertools import pairwise, permutations, product
from math import comb


def tail(n, k, p):
    return sum(comb(n, j) * p**j * (1 - p)**(n-j) for j in range(k, n + 1))


def plan(n):
    threshold = next(i for i in range(n + 1) if tail(n, i, Fraction(1, 2)) <= Fraction(1, 20))
    return threshold, [tail(n, threshold, Fraction(p, 100)) for p in (50, 60, 70, 75, 80)]


def feasibility():
    """Ten orders per domain for the five editor conditions and five fresh forms."""
    arms = ("LC", "LE", "EG", "EC", "EE")
    forms = "ABCDE"
    pattern = (0, 1, 4, 2, 3)
    rows = []
    for direction in (1, -1):
        for i in range(5):
            rows.append([(arms[(i+j) % 5], forms[(i+2*j) % 5]) for j in pattern[::direction]])
    if Counter(item for row in rows for item in row) != Counter({k: 2 for k in product(arms, forms)}):
        raise AssertionError("arm and form not crossed")
    for axis, names in enumerate((arms, forms)):
        schedules = [[item[axis] for item in row] for row in rows]
        if not all(set(s) == set(names) for s in schedules):
            raise AssertionError("repeated form or arm")
        if any(Counter(slot) != Counter({k: 2 for k in names}) for slot in zip(*schedules, strict=True)):
            raise AssertionError("position imbalance")
        transitions = Counter(k for row in schedules for k in pairwise(row))
        if transitions != Counter({k: 2 for k in permutations(names, 2)}):
            raise AssertionError("carryover imbalance")
    return rows


def positions(order):
    """Eight assignments cross the first domain, first tool and form for assisted Lean."""
    if order not in range(8):
        raise ValueError("one of eight orders required")
    domains = ["join", "literal"][::(-1 if order & 1 else 1)]
    tools = ["LE", "EG"][::(-1 if order & 2 else 1)]
    forms = ["A", "B"][::(-1 if order & 4 else 1)]
    for index, domain in enumerate(domains):
        for tool in tools[::(-1 if index else 1)]:
            yield domain, tool, forms[(tool == "EG") ^ index]


def check():
    for i, schedule in enumerate(feasibility()):
        print("feasibility", i, *("-".join(s) for s in schedule))
    orders = [list(positions(i)) for i in range(8)]
    for order in orders:
        if len({(domain, form) for domain, _, form in order}) != 4:
            raise AssertionError("repeated task")
    for position in zip(*orders, strict=True):
        if len(set(position)) != 8:
            raise AssertionError("unbalanced block")
    for n in (16, 24, 32, 40, 48, 56, 64, 72):
        threshold, probabilities = plan(n)
        print(n, threshold, *(f"{float(p):.6f}" for p in probabilities))
    k, p = plan(32)
    if k != 22 or 1 - 4 * (1 - p[-1]) < Fraction(4, 5):
        raise AssertionError("expected four-condition sensitivity at p = 0.8")
    for i, order in enumerate(orders):
        print(i, *("-".join(block) for block in order))


if __name__ == "__main__":
    check()
