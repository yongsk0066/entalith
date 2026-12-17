"""Challenge a row attribution independently of the verdict on a conflict pair."""
from __future__ import annotations

from itertools import zip_longest

from repair.affine import Problem, dot
from repair.producer import Basis, equations, readings


def changes(a, b):
    if a["inputs"] != b["inputs"]:
        yield dict(field="inputs", before=a["inputs"], after=b["inputs"])
    for field, rows, bits in (("equation", "equations", "rhs"), ("project", "project", "offset"),
                              ("observe", "observe", "bias")):
        def values(branch):
            return zip(branch[rows], branch[bits], strict=True)

        for i, (old, new) in enumerate(zip_longest(values(a), values(b))):
            if old != new:
                yield dict(field=field, row=i, before=old, after=new)


def omit(problem: Problem, bit: int, row: int) -> dict:
    """Give a checkable bypass or two feasible words after dropping one occurrence."""
    branch = problem.branch
    before = equations(branch)
    reduced = before.copy()
    reduced[row] = ("0" * branch["inputs"], "0")
    basis = Basis(reduced)
    if basis.contradiction is not None:
        raise ValueError("expected a live earlier branch")
    mask, bias = list(readings(branch))[bit]
    residual, rhs, selected = basis.reduce(mask, bias)
    if not residual:
        alternative = basis.mix(selected)
        if rhs != int(problem.answer[bit]) or alternative[row] != "0" or not problem.factor(bit, alternative):
            raise ValueError("invalid bypass combination")
        return dict(row=row, necessary=False, bypass=alternative)
    width = branch["inputs"]
    x, y = basis.assignment(width), basis.counterpoint(width, residual)
    # Check the two points from scratch, even if the search returned bad digits.
    relaxed = dict(branch, equations=[m for m, _ in reduced], rhs="".join(b for _, b in reduced))
    check = Problem(relaxed, problem.answer, "observation", None)
    a, b = check.witness(x), check.witness(y)
    if not a or not b or a[1][bit] == b[1][bit] or dot(before[row][0], x) == dot(before[row][0], y):
        raise ValueError("invalid pair for deletion of one earlier row")
    return dict(row=row, necessary=True, without=[x, y], readings=[a[1], b[1]])


def dependencies(before, after, answer, mixes, samples):
    """One result per lost bit on common columns. Counterexamples need not be canonical."""
    if (before["id"] != after["id"] or before["inputs"] != after["inputs"]
            or len(before["observe"]) != len(after["observe"])
            or any(s["branch"] != after["id"] for s in samples)):
        return []
    left, right = samples
    now = Problem(after, answer, "observation", None)
    old = Problem(before, answer, "observation", None)
    for sample in samples:
        value = now.witness(sample["input"])
        if not value or value[1] != sample["reading"]:
            raise ValueError("conflict sample does not match the selected reading")
    separating = [j for j, mask in enumerate(before["equations"])
                  if dot(mask, left["input"]) != dot(mask, right["input"])]
    results = []
    for bit, (prior, current, mix) in enumerate(zip(readings(before), readings(after), mixes, strict=True)):
        if prior[0] != current[0] or left["reading"][bit] == right["reading"][bit]:
            continue
        if answer is not None and not old.factor(bit, mix):
            raise ValueError("earlier combination is invalid")
        used = [j for j, take in enumerate(mix) if take == "1"]
        causes = [j for j in used if j in separating]
        if len(causes) % 2 != 1:
            raise ValueError("pair and previous proof disagree about separation parity")
        # This very combination witnesses omission of every row outside its support.
        tests = [omit(old, bit, row) for row in used] if answer is not None else []
        results.append(dict(bit=bit, combination=mix, used=used, separating=separating,
                            previous_rows=causes, required=[t["row"] for t in tests if t["necessary"]],
                            deletions=tests))
    return results


def attribute(report, earlier, current, samples):
    """Restrict proof-specific claims to a factor consumed by the checked last agreement."""
    if not report.get("approved") or report.get("goal_sha256") != earlier.identity:
        raise ValueError("expected successful replay of the selected earlier contract")
    branch, other = [s["branch"] for s in samples]
    if branch != other:
        raise ValueError("a cross-branch conflict needs a separate analysis")
    before, after = (next((b for b in g.description["branches"] if b["id"] == branch), None)
                     for g in (earlier, current))
    if not before or not after:
        raise ValueError("missing branch identity")
    steps = report["derivation"]
    if not steps or steps[-1]["rule"] != "agree":
        raise ValueError("expected a checked final agreement")
    direct = {a for step in steps[:-1] if step["rule"] == "factor"
              and step["label"] in steps[-1]["arguments"] for a in step["arguments"]}
    cert, = (c for c in report["model"]["certificates"]
             if c["branch"] == branch and c["name"] in direct and c["stage"] == "observation")
    mixes = [format(n, f"0{len(before['rhs'])}b")[::-1] for n in cert["mix"]]
    rows = dependencies(before, after, earlier.description["answer"], mixes, samples)
    if not rows:
        raise ValueError("no lost bit with the same linear reading and input coordinates")
    return dict(branch=branch, certificate=cert["name"], first=next(changes(before, after), None),
                bits=rows)


def challenge(detail, bit, row, role):
    selected = next((b for b in detail["bits"] if b["bit"] == bit), None)
    if selected is None:
        raise ValueError("select a lost bit with a common linear reading")
    first = detail["first"] or {}
    return row in dict(cause=selected["previous_rows"], used=selected["used"],
                       required=selected["required"], separating=selected["separating"],
                       first=[first["row"]] if first.get("field") == "equation" else [])[role]
