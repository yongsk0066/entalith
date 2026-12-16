"""Count changed lines in reviewed fixtures under the original comparison rule."""
from difflib import SequenceMatcher
import re

MODIFIERS = r"^\s*(?:(?:private|protected|public|noncomputable)\s+)*"
THEOREM = re.compile(MODIFIERS + r"theorem(?:\s|$)")
EVIDENCE = re.compile(r"^\s*(?:claim|certificate)(?:\s|$)")


def texts(text, lean):
    lines = [s for s in text.splitlines() if s.strip() and not s.strip().startswith("--")]
    marker = THEOREM if lean else EVIDENCE
    # A failed draft may contain only a model. Count those lines as source.
    start = next((i for i, s in enumerate(lines) if marker.match(s)), len(lines))
    proof = [s for s in lines[start:] if s.strip() != "end Study"]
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
