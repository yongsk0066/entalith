"""Untrusted binary row reduction shared with the whole-file experiment."""


class NoCertificate(ValueError):
    """A candidate counterexample. Consumers must check it independently."""

    def __init__(self, branch: int, output: int, word: str):
        super().__init__(f"no proposed certificate for branch {branch}, output {output}")
        self.word = word


def solve(branch: dict, answer: str) -> tuple[str | None, list[str]]:
    """Return an assignment and factors, or no assignment and one refutation."""
    # Use the leftmost printed bit as the high bit throughout this producer.
    # Each pivot retains a mask of the equations XORed to obtain it.
    pivots = {}
    width = len(branch["equations"])

    def reduce_row(mask, bit, combination):
        while mask:
            pivot = 1 << (mask.bit_length() - 1)
            if pivot not in pivots:
                break
            row, rhs, used = pivots[pivot]
            mask ^= row
            bit ^= rhs
            combination ^= used
        return mask, bit, combination

    for i, (row, rhs) in enumerate(zip(branch["equations"], branch["rhs"], strict=True)):
        equation = reduce_row(int(row, 2), int(rhs), 1 << (width - 1 - i))
        mask, bit, _ = equation
        if mask:
            pivots[1 << (mask.bit_length() - 1)] = equation
        elif bit:
            return None, [format(equation[2], f"0{width}b")]

    def assignment(free=0):
        value = free
        for pivot in sorted(pivots):
            mask, bit, _ = pivots[pivot]
            if (mask & value).bit_count() % 2 != bit:
                value |= pivot
        return value

    def word(n):
        return format(n, f"0{branch['inputs']}b")

    value = assignment()
    mix = []
    for i, row in enumerate(branch["observe"]):
        mask = 0
        bit = int(branch["bias"][i])
        for pick, project, offset in zip(row, branch["project"], branch["offset"], strict=True):
            if pick == "1":
                mask ^= int(project, 2)
                bit ^= int(offset)
        residual, result, combination = reduce_row(mask, bit, 0)
        if residual or result != int(answer[i]):
            # An unreduced leading bit is free. If this assignment agrees,
            # toggle that bit and recompute the dependent pivot bits.
            other = value
            if residual and (bit ^ ((mask & value).bit_count() % 2)) == int(answer[i]):
                other = assignment(1 << (residual.bit_length() - 1))
            raise NoCertificate(branch["id"], i, word(other))
        mix.append(format(combination, f"0{width}b"))
    return word(value), mix
