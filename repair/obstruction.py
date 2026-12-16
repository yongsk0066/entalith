"""Propose small refutations. Replay is a separate, explicit decision."""
from __future__ import annotations

from repair.affine import Problem
from repair.producer import Basis, equations, readings


def propose(goal):
    """Check each proposed point by direct evaluation before displaying it.

    Keep one feasible sample. A differing sample from another branch also
    suffices. If all branches are empty, require a contradiction for each.
    Search errors never supply a negative result.
    """
    obj = goal.description
    answer = obj["answer"]
    header = dict(format="entalith.obstruction/1", goal_sha256=goal.identity)
    first, contradictions = None, []
    for branch in obj["branches"]:
        problem = Problem(branch, answer, "new", None)
        basis = Basis(equations(branch))
        key = branch["id"]
        if basis.contradiction is not None:
            if not all(problem.checks(None, [basis.contradiction])):
                raise ValueError("invalid contradiction candidate")
            contradictions.append(dict(branch=key, mix=basis.contradiction))
            continue
        width = branch["inputs"]
        words = [basis.assignment(width)]
        for mask, bit in readings(branch):
            residual, _, _ = basis.reduce(mask, bit)
            if residual:
                words.append(basis.counterpoint(width, residual))
                break
        for word in words:
            result = problem.witness(word)
            if result is None:
                raise ValueError("invalid sample candidate")
            sample = dict(branch=key, input=word, reading=result[1])
            if first is None:
                first = sample
            elif first["reading"] != sample["reading"]:
                return dict(header, kind="conflict", samples=[first, sample])
    if first is None:
        return dict(header, kind="empty", contradictions=contradictions)
    if first["reading"] != answer:
        return dict(header, kind="different", samples=[first])
    return None


def explain(evidence):
    kind = evidence["kind"]
    if kind == "empty":
        return "Candidate empty domain. Each branch has a combination deriving 0 = 1."
    samples = ", ".join(f"branch {s['branch']} input {s['input']} reads {s['reading']}"
                        for s in evidence["samples"])
    if kind == "conflict":
        return "Candidate conflict between two permitted inputs. " + samples
    return "Candidate against this answer only. " + samples
