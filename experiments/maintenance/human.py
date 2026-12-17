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


def feasibility_edits(rows):
    """Alternate the first outcome on the second occurrence of each arm and form."""
    schedules = []
    for i, row in enumerate(rows):
        # Rotate a run of three repairs across the forward orders. Each
        # reversed row gets the complementary kind on the same arm and form.
        first = ["R" if (j + i) % 5 < 3 else "L" for j in range(5)]
        if i >= 5:
            first = ["L" if k == "R" else "R" for k in reversed(first)]
        schedules.append([(*item, k) for item, k in zip(row, first, strict=True)])
    kinds = [tuple(k for _, _, k in row) for row in schedules]
    if len(set(kinds)) != 10 or any(row.count("R") not in (2, 3) for row in kinds):
        raise AssertionError("unvaried feasibility orders")
    if any(slot.count("R") != 5 for slot in zip(*kinds, strict=True)):
        raise AssertionError("first edit tied to position")
    if len({block for row in schedules for block in row}) != 50:
        raise AssertionError("first edit tied to arm and form")
    return schedules


def primary_edits(order):
    """Cross the two first outcomes independently, then switch within each tool."""
    for a, b in product("RL", repeat=2):
        first = (a, b, "L" if b == "R" else "R", "L" if a == "R" else "R")
        yield [(*item, k) for item, k in zip(order, first, strict=True)]


def check_primary(schedules):
    domains, tools = ("join", "literal"), ("LE", "EG")
    expected = Counter({cell: 2 for cell in product(domains, tools, "AB", "RL")})
    for row in schedules:
        if {(d, form) for d, _, form, _ in row} != set(product(domains, "AB")):
            raise AssertionError("repeated form within pair")
        if {(tool, k) for _, tool, _, k in row} != set(product(tools, "RL")):
            raise AssertionError("first edit tied to tool within pair")
    for slot in zip(*schedules, strict=True):
        if Counter(slot) != expected:
            raise AssertionError("first edit tied to domain, tool, form and position")
    for domain in domains:
        orders = Counter(tuple(k for d, _, _, k in row if d == domain) for row in schedules)
        if orders != Counter({p: 8 for p in product("RL", repeat=2)}):
            raise AssertionError("unbalanced comparison order")


def check():
    for i, schedule in enumerate(feasibility_edits(feasibility())):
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
    schedules = [row for order in orders for row in primary_edits(order)]
    check_primary(schedules)
    for i, row in enumerate(schedules):
        print("primary", i, *("-".join(block) for block in row))


if __name__ == "__main__":
    check()
