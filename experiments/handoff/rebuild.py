"""Isolated construction trials for one earlier factor and one current reading.

All helpers consume already decoded models. Nothing here authorizes acceptance.
No result silently changes a preservation or correspondence question to a
current-answer question.
"""
from dataclasses import dataclass

from repair.affine import Problem, combine, dot
from repair.change import mapping, transform
from repair.producer import Basis, equations, readings
from repair.transport import NoSubstitution, RangeGap, solve_map


@dataclass(frozen=True)
class Candidate:
    word: str | None
    mix: list[str]
    # One strategy per output. Record contributing earlier occurrences only.
    # A recheck uses their positions as coefficients, not their earlier values.
    route: tuple[str, ...]
    used: tuple[tuple[int, ...], ...] = ()
    fallback: str | None = None


STRATEGIES = ("fresh", "occurrence", "recheck", "restore", "residual", "affine")


def construct(old, now, answer, prior, strategy):
    """Add one reuse step at a time. The affine route is independent."""
    if strategy not in STRATEGIES:
        raise ValueError("unknown strategy")
    current = Problem(now, answer, "new", None)

    def fresh(reason=None):
        word, mix = current.generate()
        return Candidate(word, mix, ("fresh",) * len(mix), fallback=reason)

    if strategy == "fresh":
        return fresh()
    previous = Problem(old, answer, "observation", None)
    if not all(previous.checks(*prior)):
        raise ValueError("invalid previous evidence")
    word, mixes = prior
    after = equations(now)
    basis = None

    def space():
        nonlocal basis
        if basis is None:
            basis = Basis(after)
        return basis

    if old["id"] != now["id"] or (strategy != "affine" and old["inputs"] != now["inputs"]):
        return fresh("different coordinates")
    witness = current.witness(word)
    if witness is None or witness[1] != answer:
        if space().contradiction is not None:
            return fresh("empty branch")
        word = space().assignment(now["inputs"])
        witness = current.witness(word)
        if witness is None or witness[1] != answer:
            return fresh("no witness for this answer")
    used = tuple(tuple(i for i, bit in enumerate(mix) if bit == "1") for mix in mixes)
    contributed = list(used)
    if strategy == "affine":
        try:
            _, c, _ = solve_map(old, now)
        except RangeGap:
            return fresh("range gap")
        except NoSubstitution:
            return fresh("no substitution")
        factors = [combine(mix, c) for mix in mixes]
        labels = ["affine" if "1" in row else "zero product" for row in factors]
        contributed = [tuple(i for i in ids if "1" in c[i]) if "1" in row else ()
                       for ids, row in zip(used, factors, strict=True)]
    else:
        before = equations(old)
        positions = mapping(before, after)
        width = len(after)
        cache, factors, labels = {}, [], []
        for i, ((mask, bit), mix) in enumerate(zip(readings(now), mixes, strict=True)):
            if strategy != "occurrence" and current.factor(i, mix):
                labels.append("recheck")
                factors.append(mix)
                continue
            moved = transform(mix, positions, width)
            if moved is not None and current.factor(i, moved):
                labels.append("occurrence")
                factors.append(moved)
                continue
            guess = 0
            label = "solve"
            if strategy in ("restore", "residual"):
                missing = False
                for j in used[i]:
                    if j not in cache:
                        row, rhs = before[j]
                        left, value, weights = space().reduce(int(row, 2), int(rhs))
                        cache[j] = None if left or value else weights
                    if cache[j] is None:
                        missing = True
                    else:
                        guess ^= cache[j]
                contributed[i] = tuple(j for j in used[i] if cache[j])
                if not missing and current.factor(i, space().mix(guess)):
                    labels.append("restore")
                    factors.append(space().mix(guess))
                    continue
                if strategy == "residual" and guess:
                    label = "residual"
                    selected = space().mix(guess)
                    mask ^= int(combine(selected, now["equations"]), 2)
                    bit ^= dot(selected, now["rhs"])
                else:
                    guess = 0
            left, value, weights = space().reduce(mask, bit ^ int(answer[i]), guess)
            if left or value:
                return fresh("unresolved output")
            labels.append(label)
            factors.append(space().mix(weights))
    if not all(current.checks(word, factors)):
        raise ValueError("new factor failed independent equations")
    return Candidate(word, factors, tuple(labels),
                     tuple(() if label == "solve" else ids for label, ids in zip(labels, contributed, strict=True)))
