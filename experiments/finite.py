"""Exhaustive toy controls. All counts describe constructed cases."""
from collections import Counter
from itertools import product


def check(ok, case):
    if not ok:
        raise ValueError(case)


def classify(lower, upper):
    if not upper:
        return "empty"
    if len(lower) > 1:
        return "ambiguous"
    if lower and len(upper) == 1:
        return "unique"
    return "unknown"


def affine():
    """Two rows, two unknown bits, one output bit, and an affine offset."""
    bits = range(4)
    counts = Counter()
    outputs = []

    def dot(a, b):
        return (a & b).bit_count() % 2

    def apply(r, s, x):
        return dot(r, x) + 2 * dot(s, x)

    def combine(r, s, m):
        return (r if m & 1 else 0) ^ (s if m & 2 else 0)

    for r, s, b, f, c in product(bits, bits, bits, bits, range(2)):
        solutions = [x for x in bits if apply(r, s, x) == b]
        truth = {dot(f, x) ^ c for x in solutions}
        values = {dot(m, b) ^ c for m in bits if combine(r, s, m) == f}
        unique = values if solutions else set()
        ambiguous = bool(solutions) and any(apply(r, s, h) == 0 and dot(f, h) for h in bits)
        empty = any(combine(r, s, m) == 0 and dot(m, b) for m in bits)
        check(unique == (truth if len(truth) == 1 else set())
              and ambiguous == (len(truth) == 2) and empty == (not truth), (r, s, b, f, c))
        counts[classify(truth, truth)] += 1
        if values and empty:
            counts["factorization_without_solution"] += 1
        outputs.append(truth)
    print("affine", dict(counts))
    pairs = Counter()
    for left, right in product(outputs, repeat=2):
        union = left | right
        pairs[classify(union, union)] += 1
        if len(left) == 1 and len(union) > 1:
            pairs["wrong_if_stopping_at_left"] += 1
        if len(left) == len(right) == 1 and left != right:
            pairs["disagreeing_singletons"] += 1
    print("ordered pairs", dict(pairs))


def bounds():
    """Each world is outside U, in U only, in W and U, or in all three."""
    counts = Counter()
    mistakes = Counter()
    for state in product(range(4), repeat=8):
        lower, real, upper = ({i % 2 for i, x in enumerate(state) if x >= cut}
                              for cut in (3, 2, 1))
        answer = classify(lower, upper)
        truth = ("empty", "unique", "ambiguous")[len(real)]
        check(answer in (truth, "unknown"), state)
        counts[truth, answer] += 1
        if len(lower) == 1 and len(real) != 1:
            mistakes["lower_only"] += 1
        if len(upper) > 1 and len(real) != 2:
            mistakes["upper_only"] += 1
    print("bounds", dict(counts))
    print("incorrect decisions", dict(mistakes))


if __name__ == "__main__":
    affine()
    bounds()
