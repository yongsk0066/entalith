"""Finite differential checks for the independent Lean results in this directory."""
import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "tools")]
from experiments.maintenance.affine_pairs import (
    AFFINE, LINEAR, WORDS, VALUE, COMPOSE, rows, word, require,
)
from rebuild import construct
from repair.transport import Incompatible, prescribe
from repair.affine import Problem
from repair.change import mapping, transform
from repair.producer import Basis, equations, solve


def row(fn, i):
    # Two displayed coefficients, then the affine constant. Column zero is bit zero.
    return (fn >> (2*i) & 3) | (fn >> (4+i) & 1) << 2


def total(values, mix):
    result = 0
    while mix:
        low = mix & -mix
        result ^= values[low.bit_length() - 1]
        mix ^= low
    return result


def passes(n, m, k, equations, witness, mix, reading, answer, offset):
    if (not 1 <= n <= 32 or not 1 <= m <= 16 or not 1 <= k <= 16 or len(equations) != m
            or any(len(group) != k for group in (mix, reading, answer, offset))
            or type(witness) is not int or not 0 <= witness < 1 << n):
        return False
    for group, width in ((equations, n+1), (mix, m), (reading, n), (answer, 1), (offset, 1)):
        if any(type(x) is not int or not 0 <= x < 1 << width for x in group):
            return False
    return (all((x & witness).bit_count() % 2 == x >> n for x in equations)
            and all(total(equations, h) == f | (y ^ u) << n
                    for h, f, y, u in zip(mix, reading, answer, offset, strict=True)))


def boundaries():
    take = Random(6032).getrandbits
    count = 0
    for n, m, k in product(range(1, 33), range(1, 17), range(1, 17)):
        w = take(n)
        linear = [1 << (n-1)] + [take(n) for _ in range(m-1)]
        rhs = [(x & w).bit_count() & 1 for x in linear]
        a = [x | y << n for x, y in zip(linear, rhs, strict=True)]
        mix = [take(m) for _ in range(k)]
        f = [total(linear, h) for h in mix]
        shift = [take(1) for _ in mix]
        answer = [total(rhs, h) ^ u for h, u in zip(mix, shift, strict=True)]

        def flip(v, bit):
            return [v[0] ^ (1 << bit), *v[1:]]

        def ok(x=a, witness=w, selected=mix, value=answer, *, shape=(n, m, k), reading=f, offset=shift):
            return passes(*shape, x, witness, selected, reading, value, offset)

        cases = [ok(), ok(witness=w ^ (1 << (n-1))), ok(x=flip(a, n)), ok(x=flip(a, n+1)),
                 ok(value=flip(answer, 0)), ok(selected=flip(mix, m)), ok(witness=w | 1 << n),
                 ok(x=a[1:]), ok(selected=mix + [0]), ok(x=[-1, *a[1:]]), ok(witness=True)]
        require(cases[0] and not any(cases[1:]), (n, m, k, cases))
        count += len(cases)
    return count


def branch(a, f):
    return dict(id=0, inputs=2, equations=rows(a), rhs=word(a >> 4), project=rows(f),
                offset=word(f >> 4), observe=rows(9), bias="00")


def compositions():
    # Encode each affine function by its complete truth table. A left
    # signature may have several preimages, counted with multiplicity.
    code = {v: i for i, v in enumerate(VALUE)}
    require(len(code) == len(AFFINE), "truth table collision")
    mul = [[code[v] for v in values] for values in COMPOSE]
    by_answer = defaultdict(list)
    readers = defaultdict(list)
    accepted = checks = 0
    for a, f in product(AFFINE, repeat=2):
        live = {x for x in WORDS if not VALUE[a][x]}
        aug = [row(a, i) for i in (0, 1)]
        for m, y in product(LINEAR, WORDS):
            expected = all(VALUE[m][VALUE[a][x]] == VALUE[f][x] ^ y for x in WORDS)
            combined = all(total(aug, (m >> (2*i)) & 3) == row(f ^ (y << 4), i) for i in (0, 1))
            for w in WORDS:
                feasible = all((x & w).bit_count() % 2 == x >> 2 for x in aug)
                require((combined and feasible) == (expected and w in live), (a, f, m, y, w))
                checks += 1
                accepted += combined and feasible
        values = {VALUE[f][x] for x in live}
        if len(values) == 1:
            answer, = values
            factors = {m for m in LINEAR if mul[m][a] == f ^ (answer << 4)}
            require(factors, (a, f))
            by_answer[answer].append((a, f, live, factors))
            if f & 15:
                obj = branch(a, f)
                readers[f, answer].append((obj, solve(obj, word(answer))))
    pairs = valid = disjoint = products = 0
    for group in by_answer.values():
        require(len(group) == 457, "answer group")
        for a, f, old, mixes in group:
            maps = Counter((mul[a][d], mul[f][d]) for d in AFFINE)
            for b, g, now, current in group:
                pairs += 1
                found = False
                for c in LINEAR:
                    count = maps.get((mul[c][b], g), 0)
                    if count:
                        found = True
                        for m in mixes:
                            require(mul[m][c] in current, (a, f, b, g, m, c))
                            products += count
                valid += found
                disjoint += found and old.isdisjoint(now)
    return (dict(checks=checks, accepted=accepted, pairs=pairs, affine=valid,
                 disjoint=disjoint, products=products), readers)


def reuse(readers):
    counts, strategies = Counter(), defaultdict(Counter)
    for (_, y), group in readers.items():
        answer = word(y)
        for (old, prior), (now, fresh) in product(group, repeat=2):
            before, after = equations(old), equations(now)
            basis, positions = Basis(after), mapping(before, after)
            _, mixes = prior
            direct = all(transform(h, positions, 2) is not None for h in mixes)
            span = all(basis.reduce(int(mask, 2), int(bit))[:2] == (0, 0)
                       for j, (mask, bit) in enumerate(before) if any(h[j] == "1" for h in mixes))
            current = Problem(now, answer, "observation", None)
            holds = all(current.factor(i, h) for i, h in enumerate(mixes))
            require(not direct or span, (before, after))
            counts["direct" if direct else "span" if span else "other", holds] += 1
            require(all(current.checks(*fresh)), (now, fresh))
            for strategy in ("occurrence", "recheck", "restore", "residual"):
                candidate = construct(old, now, answer, prior, strategy)
                require(candidate.word is not None and not candidate.fallback, (old, now, candidate))
                require(all(current.checks(candidate.word, candidate.mix)), candidate)
                if direct or (strategy != "occurrence" and holds) or (strategy in ("restore", "residual") and span):
                    require(not set(candidate.route) & {"solve", "residual"}, candidate)
                strategies[strategy].update(candidate.route)
    return dict(pairs=sum(counts.values()), by_class={key: dict(holds=counts[key, True],
                fails=counts[key, False]) for key in ("direct", "span", "other")}, outputs=strategies)


def joint():
    """Compare constructive interpolation with every map on the whole space."""
    forms = [tuple(((mask & x).bit_count() & 1) ^ bit for x in WORDS)
             for mask, bit in product(WORDS, (0, 1))]
    systems = []
    for i, j in product(range(8), repeat=2):
        a, f = forms[i], forms[j]
        live = [x for x in WORDS if not a[x]]
        if len({f[x] for x in live}) == 1:
            obj = dict(id=0, inputs=2, equations=[word(i >> 1)], rhs=str(i & 1),
                       project=[word(j >> 1)], offset=str(j & 1), observe=["1"], bias="0")
            systems.append((a, f, live, obj))
    groups, counts = 0, Counter()
    for (a, f, old, first), (b, g, new, last), c in product(systems, systems, (0, 1)):
        allowed = [i for i, table in enumerate(VALUE)
                   if all(a[table[x]] == c*b[x] and f[table[x]] == g[x] for x in WORDS)]
        if not allowed:
            continue
        groups += 1
        sub = rows(allowed[0]), [str(c)], word(allowed[0] >> 4)
        for targets in product((None, *WORDS), repeat=len(new)):
            points = [(x, y) for x, y in zip(new, targets, strict=True) if y is not None]
            exact = any(all(VALUE[i][x] == y for x, y in points) for i in allowed)
            feasible = all(y in old and f[y] == g[x] for x, y in points)
            try:
                prescribe(first, last, sub, word(new[0]), [(word(x), word(y)) for x, y in points])
            except Incompatible as exc:
                require(not exact and str(exc) == ("affine relation" if feasible else "individual point"),
                        (first, last, points, exc))
                counts[str(exc)] += 1
            else:
                require(exact, (first, last, points))
                counts["possible"] += 1
    return dict(groups=groups, instances=sum(counts.values()), outcomes=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result, readers = compositions()
    print("Compositions", result)
    results = dict(two_bits=result, boundaries=boundaries(), fixed_reader=reuse(readers), joint=joint())
    target = HERE / "algebra.json"
    contents = json.dumps(results, indent=2, sort_keys=True) + "\n"
    print(contents, end="")
    if args.record:
        target.write_text(contents)
    else:
        require(target.read_text() == contents, "differential results changed")


if __name__ == "__main__":
    main()
