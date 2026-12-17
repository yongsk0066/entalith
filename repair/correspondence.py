"""Challenge a supplied transport at selected inputs, without solving for a new one."""
from __future__ import annotations

from evidence import Submission
from goals import OBSERVATION, Goal, canonical
from repair.affine import Problem, digits
from repair.producer import Basis, equations


def coverage(branch, words):
    """Compare the augmented span with the current solution space.

    The caller supplies nonempty, feasible inputs. Recover a point outside
    their affine span whenever the ranks differ.
    """
    width = branch["inputs"]
    current = Basis(equations(branch))
    selected = Basis([("1" + word, 0) for word in words])
    dimension = width - len(current.pivots)
    span = len(selected.pivots) - 1
    missing = None
    free = [1 << j for j in range(width) if 1 << j not in current.pivots]
    for bits in [0, *free]:
        word = current.assignment(width, bits)
        residual, _, _ = selected.reduce(int("1" + word, 2), 0)
        if residual:
            missing = word
            break
    if span < 0 or span > dimension or (missing is None) != (span == dimension):
        raise ValueError("inconsistent affine span")
    return dict(current_dimension=dimension, selected_dimension=span,
                spans_current=missing is None, outside_span=missing)


def correspondence(earlier, current, evidence, points):
    """Evaluate the one replayed map. Never fit a new map to the requested pairs."""
    old, = earlier.description["branches"]
    now, = current.description["branches"]
    prior = Problem(old, earlier.description["answer"], "new", None)
    present = Problem(now, current.description["answer"], "new", None)
    results = []
    for x, y in points:
        if not digits(x, now["inputs"]) or not digits(y, old["inputs"]):
            raise ValueError("select complete input words in printed bit order")
        actual = "".join(str(((int(row, 2) & int(x, 2)).bit_count() % 2) ^ int(bit))
                         for row, bit in zip(evidence["columns"], evidence["shift"], strict=True))
        target, origin = present.witness(x), prior.witness(y)
        matches = bool(target and origin and target[1] == origin[1] and actual == y)
        results.append(dict(current=x, earlier=y, image=actual, current_feasible=target is not None,
                            earlier_feasible=origin is not None, matches=matches))
    if not results:
        raise ValueError("select at least one pair")
    summary = coverage(now, [x for x, _ in points]) if all(r["matches"] for r in results) else None
    return results, summary


def obligation(current, evidence, points):
    """Apply the two matrices to every odd XOR of the selected columns.

    The independent question contains the columns themselves. Never reduce
    them to the expected images before handing the problem to the verifier.
    """
    branch, = current.description["branches"]
    width = branch["inputs"]
    matrix, shift = evidence["columns"], evidence["shift"]
    if not 1 <= len(points) <= 32 or width >= 16:
        raise ValueError("the pair proof needs 1..32 pairs and room for the image in a 16-bit projection")
    if (len(matrix) != len(shift) or any(not digits(row, width) for row in matrix)
            or any(not digits(x, width) or not digits(y, len(shift)) for x, y in points)):
        raise ValueError("point or map width")
    chunk = min(16 - width, max(len(matrix), len(branch["rhs"])))
    xs, ys = (["".join(col) for col in zip(*words, strict=True)]
              for words in zip(*points, strict=True))
    branches = []

    def append(project, rows, bias):
        padding = chunk - len(rows)
        branches.append(dict(id=len(branches), inputs=len(points), equations=["1"*len(points)], rhs="1",
                             project=project, offset="0"*len(project),
                             observe=rows + ["0"*len(project)]*padding, bias=bias + "0"*padding))

    # AX = b on the current side. D X + z = Y on the earlier side.
    for i in range(0, len(branch["rhs"]), chunk):
        append(xs, branch["equations"][i:i+chunk], branch["rhs"][i:i+chunk])
    for i in range(0, len(matrix), chunk):
        block = matrix[i:i+chunk]
        rows = [row + "0"*j + "1" + "0"*(len(block)-1-j) for j, row in enumerate(block)]
        append(xs + ys[i:i+chunk], rows, shift[i:i+chunk])
    epoch, answer = current.description["epoch"], "0"*chunk
    goal = Goal.from_file(canonical(dict(format=OBSERVATION, epoch=epoch, answer=answer, branches=branches)))

    lines = ["module Correspondence;", "import affine;",
             f"contract images = unique bits {answer} at {epoch};"]
    for i, part in enumerate(branches):
        lines.extend([f"branch block{i} id {i} inputs {len(points)} {{", f"  equation {'1'*len(points)} = 1;"])
        lines.extend(f"  project {row} xor 0;" for row in part["project"])
        lines.extend(f"  observe {row} xor {bias};"
                     for row, bias in zip(part["observe"], part["bias"], strict=True))
        lines.append("}")
    # A unit vector selects the first point. Each output must be either
    # zero or the parity row before applying its bias.
    for i, part in enumerate(branches):
        lines.extend([f"certificate check{i} for block{i} at {epoch} observes {answer} {{",
                      f"  witness 1{'0'*(len(points)-1)};"])
        lines.extend(f"  mix {bit};" for bit in part["bias"])
        lines.append("}")
    lines.extend(["compose result using agree over branches;", "conclude result;"])
    return Submission(goal, "\n".join(lines) + "\n")
