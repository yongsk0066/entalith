"""Enumerate bit strings directly, without the masks or decoder used by the checker."""
from itertools import product


def bits(n):
    return map("".join, product("01", repeat=n))


def project(rows, offset, word):
    def parity(row):
        return sum(x == y == "1" for x, y in zip(row, word, strict=True)) % 2
    return "".join(str(parity(row) ^ int(z)) for row, z in zip(rows, offset, strict=True))


def worlds(branch):
    for word in bits(branch["inputs"]):
        if project(branch["equations"], "0" * len(branch["rhs"]), word) == branch["rhs"]:
            raw = project(branch["project"], branch["offset"], word)
            yield word, raw, project(branch["observe"], branch["bias"], raw)


def outcomes(goal):
    return [result for branch in goal["branches"] for _, _, result in worlds(branch)]


def tiny(*, observed):
    """All one-row systems, projections, observations and proposed answers.

    In one dimension a nonzero equation spans every possible row. With a
    zero equation the only representable row is zero. Pick a witness before
    consulting the proposed public answer.
    """
    for key in bits(7):
        a, rhs, f, offset, view, bias, answer = key
        b = {"id": 31, "inputs": 1, "equations": [a], "rhs": rhs, "project": [f],
             "offset": offset, "observe": [view], "bias": bias}
        goal = {"format": "entalith.observation/1", "epoch": 29, "answer": answer, "branches": [b]}
        candidates = list(worlds(b))
        raw = {p for _, p, _ in candidates}
        true = {z for _, _, z in candidates} == {answer}
        x, value, _ = candidates[0] if candidates else ("0", "0", "0")
        row = str(int(f) & int(view)) if observed else f
        mix = row if a == "1" else "0"
        claim = f"observes {answer}" if observed else f"gives {value}"
        steps = ("claim y using factor(w);" if observed else
                 "claim p using factor(w);\nbridge y using observe(p);")
        plan = f"""module Tiny;
import affine;
contract output = unique bits {answer} at 29;
branch one id 31 inputs 1 {{
  equation {a} = {rhs};
  project {f} xor {offset};
  observe {view} xor {bias};
}}
certificate w for one at 29 {claim} {{
  witness {x};
  mix {mix};
}}
{steps}
compose result using agree(y);
conclude result;
"""
        yield key, goal, plan, true, true and (observed or len(raw) == 1)
