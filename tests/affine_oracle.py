"""Enumerate assignments independently of the three Lean implementations."""
from collections import Counter
from itertools import product


def dot(x, y):
    return (x & y).bit_count() % 2


def check(output: str) -> None:
    bits = range(4)
    binary = range(2)
    settings = product(bits, bits, bits, bits, binary)
    counts = Counter()
    candidates = 0
    for setting, mask in zip(settings, map(int, output.splitlines()), strict=True):
        r, s, b, f, c = setting
        obs = [dot(r, x) + 2 * dot(s, x) for x in bits]
        result = [dot(f, x) ^ c for x in bits]
        feasible = {x for x in bits if obs[x] == b}
        truth = {result[x] for x in feasible}

        def factors(p, x, m):
            # Compare the two linear maps extensionally on every input.
            return (x in feasible and p == dot(m, b) ^ c
                    and all(dot(m, obs[y]) == dot(f, y) for y in bits))

        fixed = [factors(p, x, m) for p, x, m in product(binary, bits, bits)]
        split = [x in feasible and x ^ h in feasible and result[x] != result[x ^ h]
                 for x, h in product(bits, repeat=2)]
        empty = [dot(u, b) and all(dot(u, value) == 0 for value in obs) for u in bits]
        verdicts = fixed + split + empty
        expected = sum(1 << i for i, yes in enumerate(verdicts) if yes)
        if mask != expected:
            raise AssertionError(f"{setting}: differing witness bits {mask ^ expected:#x}")
        answers = {i // 16 for i, yes in enumerate(fixed) if yes}
        if (answers != (truth if len(truth) == 1 else set())
                or any(split) != (len(truth) == 2) or any(empty) != (not truth)):
            raise AssertionError(f"{setting}: decisions disagree with {truth}")
        counts[len(truth)] += 1
        candidates += len(verdicts)
    if counts != {0: 168, 1: 266, 2: 78} or candidates != 26_624:
        raise AssertionError((counts, candidates))
    print(f"affine: {candidates} witnesses, {sum(counts.values())} systems, "
          f"{counts[1]} unique, {counts[2]} ambiguous, {counts[0]} empty")
