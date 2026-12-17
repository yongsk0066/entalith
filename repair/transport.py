"""Find an affine input substitution for a single-branch theorem.

All operations are advisory. The fixed Lean rule checks the full mapping
and a new witness after rebuilding the previous proof.
"""
from __future__ import annotations

from repair.affine import Problem, combine, digits, dot, evaluate
from repair.change import mapping
from repair.producer import Basis, equations, readings


def requested_points(pairs):
    from goals import RECORD_LIMIT
    if len(pairs) > RECORD_LIMIT:
        raise ValueError(f"select up to {RECORD_LIMIT} pairs at a time")
    return tuple(map(tuple, pairs))


def outputs(branch):
    for row, bias in readings(branch):
        yield format(row, f"0{branch['inputs']}b"), bias


class NoSubstitution(ValueError):
    """No compatible affine map was found. This does not reject the new answer."""


class RangeGap(NoSubstitution):
    """A current reader value outside the previous unrestricted image."""

    def __init__(self, word, value, mix, parity):
        self.word, self.value, self.mix, self.parity = word, value, mix, parity
        super().__init__(
            f"no affine substitution. Ignoring the equations, current input {word} reads {value}. "
            f"Output mask {mix} has parity {1-parity} here but always {parity} on the earlier reader. "
            "This limits transfer. Check the current guarantee separately.")


def range_gap(old, now):
    """Zero and the unit vectors generate the affine image. Find a
    separating parity only after a failed search, ignoring the equations."""
    matrix, bias = zip(*outputs(old), strict=True)
    width = now["inputs"]
    for col in range(width + 1):
        word = format(0 if not col else 1 << (width - col), f"0{width}b")
        raw = evaluate(now["project"], now["offset"], word)
        value = evaluate(now["observe"], now["bias"], raw)
        residual = "".join(str(a ^ int(b)) for a, b in zip(bias, value, strict=True))
        mix = Basis(list(zip(matrix, residual, strict=True))).contradiction
        if mix is not None:
            if combine(mix, matrix) != "0" * old["inputs"] or dot(mix, residual) != 1:
                raise ValueError("invalid parity separator")
            return RangeGap(word, value, mix, dot(mix, value) ^ 1)
    return None


def solve_map(old, now):
    """Substitute D x + z. Solve for D and C (row-major) then the shift z.

    A D = C A', C b' + A z = b, F D = F', F z + u = u'.
    At the profile limits there are at most 1312 variables and 1056 rows.
    The last pivots govern z alone. Set its free bits to zero to keep a
    linear map whenever one exists. A missing solution is inconclusive.
    """
    n, m = old["inputs"], len(old["rhs"])
    q, p = now["inputs"], len(now["rhs"])
    shift = n*q + m*p
    width = shift + n
    constraints = []

    def constrain(positions, rhs):
        mask = sum(1 << (width - 1 - j) for j in positions)
        constraints.append((format(mask, f"0{width}b"), rhs))

    def column(row, j):
        return [i*q + j for i, bit in enumerate(row) if bit == "1"]

    def translation(row):
        return [shift + i for i, bit in enumerate(row) if bit == "1"]

    for i, (row, rhs) in enumerate(equations(old)):
        start = n*q + i*p
        for j in range(q):
            picks = [start + t for t, a in enumerate(now["equations"]) if a[j] == "1"]
            constrain(column(row, j) + picks, 0)
        constants = [start + t for t, bit in enumerate(now["rhs"]) if bit == "1"]
        constrain(translation(row) + constants, rhs)
    for (a, u), (b, v) in zip(outputs(old), outputs(now), strict=True):
        constrain(translation(a), u ^ v)
        for j, bit in enumerate(b):
            constrain(column(a, j), bit)
    basis = Basis(constraints)
    if basis.contradiction is not None:
        if gap := range_gap(old, now):
            raise gap
        raise NoSubstitution("no affine substitution of this form")
    # Prefer positional identity and matching occurrences on free columns.
    # This recovers a pure permutation exactly when it is a solution.
    seed = 0
    if n == q and old["id"] == now["id"]:
        for i in range(n):
            seed |= 1 << (width - 1 - (i*q + i))
        for i, j in enumerate(mapping(equations(old), equations(now))):
            if j is not None:
                seed |= 1 << (width - 1 - (n*q + i*p + j))
    solution = basis.assignment(width, seed & ~sum(basis.pivots))
    d = [solution[i:i+q] for i in range(0, n*q, q)]
    c = [solution[i:i+p] for i in range(n*q, shift, p)]
    z = solution[shift:]
    validate_map(old, now, d, c, z)
    return d, c, z


def validate_map(old, now, d, c, z):
    """Check both affine identities, independently of how the matrices were found."""
    if (len(d) != old["inputs"] or not digits(z, old["inputs"])
            or not all(digits(row, now["inputs"]) for row in d)
            or len(c) != len(old["rhs"]) or not all(digits(row, len(now["rhs"])) for row in c)):
        raise ValueError("invalid substitution shape")
    for weights, (row, rhs) in zip(c, equations(old), strict=True):
        if (combine(row, d) != combine(weights, now["equations"])
                or dot(weights, now["rhs"]) ^ dot(row, z) != int(rhs)):
            raise ValueError("invalid equation mapping")
    for (a, u), (b, v) in zip(outputs(old), outputs(now), strict=True):
        if combine(a, d) != b or dot(a, z) ^ u != v:
            raise ValueError("invalid observation mapping")


class Incompatible(ValueError):
    """The proposed point constraints fail a named necessary condition."""

    def __init__(self, condition, positions):
        super().__init__(condition)
        self.positions = tuple(positions)


def prescribe(old, now, substitution, witness, samples):
    """Require one D,z, keeping C and a current witness fixed.

    Extend each displacement coordinate by the same linear section
    (all free coefficients zero). Retest the full map and every pair.
    """
    d, c, z = substitution
    validate_map(old, now, d, c, z)
    prior = Problem(old, "", "new", None)
    current = Problem(now, "", "new", None)
    if current.witness(witness) is None:
        raise ValueError("invalid current witness")
    samples = list(samples)
    shifts = []
    for index, (x, y) in enumerate(samples):
        if not digits(x, now["inputs"]) or not digits(y, old["inputs"]):
            raise ValueError("point width")
        target = current.witness(x)
        if target is None:
            raise ValueError("outside current feasible set")
        origin = prior.witness(y)
        if origin is None or origin[1] != target[1]:
            raise Incompatible("individual point", [index])
        shifts.append(("1" + x, int(evaluate(d, z, x), 2) ^ int(y, 2)))
    corrected, shift = [], ""
    for i, (row, bit) in enumerate(zip(d, z, strict=True)):
        position = old["inputs"] - 1 - i
        basis = Basis([(mask, (delta >> position) & 1) for mask, delta in shifts])
        if basis.contradiction is not None:
            # Check the failing relation independently before blaming any pair.
            ids = [j for j, raw in enumerate(basis.contradiction) if raw == "1"]
            left = right = 0
            for j in ids:
                left ^= int("1" + samples[j][0], 2)
                right ^= int(samples[j][1], 2)
            if left or not right:
                raise ValueError("invalid relation diagnostic")
            raise Incompatible("affine relation", ids)
        h = basis.assignment(now["inputs"] + 1)
        shift += str(int(bit) ^ int(h[0]))
        corrected.append(format(int(row, 2) ^ int(h[1:], 2), f"0{now['inputs']}b"))
    validate_map(old, now, corrected, c, shift)
    if any(evaluate(corrected, shift, x) != y for x, y in samples):
        raise ValueError("map missed a selected point")
    return corrected, c, shift


def propose(source, previous, current, *, prior_word=None, points=()):
    before, after = previous.description, current.description
    if before["answer"] != after["answer"] or any(len(g["branches"]) != 1 for g in (before, after)):
        raise ValueError("select two single-branch observations with the same public answer")
    a, b = before["branches"][0], after["branches"][0]
    problem = Problem(b, after["answer"], "new", None)
    word = prior_word
    witness = problem.witness(word)
    if witness is None or witness[1] != problem.answer:
        basis = Basis(equations(b))
        if basis.contradiction is not None:
            raise ValueError("no current witness")
        word = basis.assignment(b["inputs"])
        witness = problem.witness(word)
        if witness is None or witness[1] != problem.answer:
            raise ValueError("the current witness fails the selected goal")
    mapping = solve_map(a, b)
    if points:
        try:
            mapping = prescribe(a, b, mapping, word, points)
        except Incompatible as exc:
            raise ValueError(f"{exc} failed at zero-based pair indices {list(exc.positions)}") from exc
    d, c, shift = mapping
    return dict(format="entalith.transport/1", kind="preserve", goal_sha256=current.identity,
                previous_goal_sha256=previous.identity, previous_source=source, witness=word,
                columns=d, equations=c, shift=shift)
