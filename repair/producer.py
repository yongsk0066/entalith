"""Untrusted binary row reduction shared by search and change analysis."""
from __future__ import annotations


class NoCertificate(ValueError):
    """A candidate counterexample. Consumers must check it independently."""

    def __init__(self, branch: int, output: int, word: str):
        super().__init__(f"no proposed certificate for branch {branch}, output {output}")
        self.word = word


def equations(branch: dict):
    return list(zip(branch["equations"], branch["rhs"], strict=True))


def readings(branch: dict):
    """Flatten both affine stages, including both translations."""
    for row, bias in zip(branch["observe"], branch["bias"], strict=True):
        mask, bit = 0, int(bias)
        for pick, project, offset in zip(row, branch["project"], branch["offset"], strict=True):
            if pick == "1":
                mask ^= int(project, 2)
                bit ^= int(offset)
        yield mask, bit


class Basis:
    """Use the leftmost printed bit as the high bit in this producer.

    Each pivot retains the occurrences XORed to obtain it. Never use an
    inconsistent basis to supply an assignment or prove existence.
    """

    def __init__(self, rows):
        self.width = len(rows)
        self.pivots = {}
        self.contradiction = None
        for i, (row, rhs) in enumerate(rows):
            equation = self.reduce(int(row, 2), int(rhs), 1 << (self.width - 1 - i))
            mask, bit, combination = equation
            if mask:
                self.pivots[1 << (mask.bit_length() - 1)] = equation
            elif bit:
                self.contradiction = self.mix(combination)
                break

    def reduce(self, mask, bit, combination=0):
        while mask:
            pivot = 1 << (mask.bit_length() - 1)
            if pivot not in self.pivots:
                break
            row, rhs, used = self.pivots[pivot]
            mask ^= row
            bit ^= rhs
            combination ^= used
        return mask, bit, combination

    def mix(self, combination):
        return format(combination, f"0{self.width}b")

    def assignment(self, width, free=0):
        if self.contradiction is not None or any(p & free for p in self.pivots):
            raise ValueError("expected a consistent system and free columns")
        value = free
        for pivot in sorted(self.pivots):
            mask, bit, _ = self.pivots[pivot]
            if (mask & value).bit_count() % 2 != bit:
                value |= pivot
        return format(value, f"0{width}b")

    def counterpoint(self, width, residual):
        # The leading bit of a nonzero residual is free. Toggling it
        # changes this output even if the first assignment was wrong.
        return self.assignment(width, 1 << (residual.bit_length() - 1))


def solve(branch: dict, answer: str) -> tuple[str | None, list[str]]:
    """Return an assignment and factors, or no assignment and one refutation."""
    basis = Basis(equations(branch))
    if basis.contradiction is not None:
        return None, [basis.contradiction]
    width = branch["inputs"]
    value = basis.assignment(width)
    mix = []
    for i, (mask, bit) in enumerate(readings(branch)):
        residual, result, combination = basis.reduce(mask, bit)
        if residual or result != int(answer[i]):
            other = value
            # A residual can still contain lower pivot columns. Its
            # constant alone is not the value at the first assignment.
            if residual and bit ^ ((mask & int(value, 2)).bit_count() % 2) == int(answer[i]):
                other = basis.counterpoint(width, residual)
            raise NoCertificate(branch["id"], i, other)
        mix.append(basis.mix(combination))
    return value, mix
