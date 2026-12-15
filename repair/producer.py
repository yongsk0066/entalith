"""Untrusted binary row reduction shared with the whole-file experiment."""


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

    value = 0
    for pivot in sorted(pivots):
        mask, bit, _ = pivots[pivot]
        if (mask & value).bit_count() % 2 != bit:
            value |= pivot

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
            raise ValueError(f"no proposed certificate for branch {branch['id']}, output {i}")
        mix.append(format(combination, f"0{width}b"))
    return format(value, f"0{branch['inputs']}b"), mix
