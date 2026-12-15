"""Generate a valid 256-record observation contract and its independent question."""
from __future__ import annotations


def bits(value, width):
    return format(value, f"0{width}b")[::-1]


def dense():
    answer = "1010101"
    goal = dict(format="entalith.observation/1", epoch=73, answer=answer, branches=[])
    body = ["module Ledger;", "import affine;", f"contract flags = unique bits {answer} at 73;"]
    proofs = []
    for b in range(5):
        # Equate corresponding low and high bits up to a constant.
        # Hide the same free bit in the two halves of each observed pair.
        equations = [bits((1 << i) | (1 << (i+16)), 32) for i in range(16)]
        rhs = bits(0xb690 ^ (b * 0x1021), 16)
        order = [(3*i + b) % 16 for i in range(15 if b else 16)]
        project = [bits(int(equations[row][::-1], 2) ^ (1 << (i % 7)), 32)
                   for i, row in enumerate(order)]
        offset = bits(0x415 + b*317, len(order))
        observe = [bits((1 << i) | (1 << (i+7)), len(order)) for i in range(7)]
        bias = "".join(str(int(t) ^ int(rhs[order[i]]) ^ int(rhs[order[i+7]]) ^
                           int(offset[i]) ^ int(offset[i+7])) for i, t in enumerate(answer))
        goal["branches"].append(dict(id=10+b, inputs=32, equations=equations, rhs=rhs,
                                     project=project, offset=offset, observe=observe, bias=bias))
        body.append(f"branch codec{b} id {b+10} inputs 32 {{")
        body.extend(f"  equation {r} = {v};" for r, v in zip(equations, rhs, strict=True))
        body.extend(f"  project {r} xor {v};" for r, v in zip(project, offset, strict=True))
        body.extend(f"  observe {r} xor {v};" for r, v in zip(observe, bias, strict=True))
        body.append("}")
        proofs.extend([f"certificate decoded{b} for codec{b} at 73 observes {answer} {{",
                       f"  witness {rhs}{'0'*16};"])
        proofs.extend("  mix " + bits((1 << order[i]) | (1 << order[i+7]), 16) + ";" for i in range(7))
        proofs.append("}")
    body.extend([*proofs, "compose result using agree over branches;", "conclude result;"])
    spaces, tail = divmod(16_384 - sum(len(line)+1 for line in body), len(body))
    text = "".join(line + " " * (spaces + (i < tail)) + "\n" for i, line in enumerate(body))
    if len(body) != 256 or len(text) != 16_384:
        raise ValueError("dense fixture changed")
    return text, goal
