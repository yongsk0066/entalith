"""Count changed lines in reviewed fixtures under the original comparison rule."""
from difflib import SequenceMatcher


def texts(text, lean):
    lines = [s for s in text.splitlines() if s.strip() and not s.strip().startswith("--")]
    markers = ("theorem ",) if lean else ("claim ", "certificate ")
    start = next(i for i, s in enumerate(lines) if s.startswith(markers))
    proof = [s for s in lines[start:] if s != "end Study"]
    return lines, proof


def distance(old, new):
    changes = SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    return sum(max(j-i, b-a) for op, i, j, a, b in changes if op != "equal")


def edits(old, new, lean):
    before, proof_before = texts(old, lean) if old else ([], [])
    after, proof_after = texts(new, lean)
    return {"proof": distance(proof_before, proof_after),
            "all": distance(before, after), "bytes": len(new.encode()),
            "lines": len(after), "proof_lines": len(proof_after)}
