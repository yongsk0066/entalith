"""Offer a single survivor-list edit from the shared Lean scheduler."""
from __future__ import annotations

from repair.surface import Draft, Edit, Source


def _field(src: Source, line: int) -> tuple[int, int]:
    row = src.records.get(line)
    if row is None:
        raise ValueError("the proposed event is missing")
    tokens = row["tokens"]
    if (row.get("block") != "schedule" or len(tokens) < 10 or tokens[0]["text"] != "narrow"
            or tokens[8]["text"] != "keep" or tokens[-1]["text"] != ";"):
        raise ValueError("expected a narrow event with a keep list")
    return src.offset(tokens[8]["span"]) + len("keep"), src.offset(tokens[-1]["span"])


def suggest(src: Source) -> list[Draft]:
    edit = src.data.get("retention")
    if edit is None or src.data["state"] != "assembled":
        return []
    line, keep = edit["line"], edit["keep"]
    record = src.data["sampling"]["records"][-1]
    if ("refusal" not in record or record["operation"] != "narrow"
            or record["span"]["line"] != line):
        return []
    start, end = _field(src, line)
    replacement = "".join(f" {n}" for n in keep)
    why = f"Line {line} must retain {keep} in order. Replay the same tickets and screen."
    return [Draft("Repair the keep list", why, (Edit(start, src.text[start:end], replacement),))]


def preserves(before: Source, after: Source) -> bool:
    """Check the byte boundary and require a complete second walk over the same jobs."""
    proposed = before.data.get("retention")
    if proposed is None:
        return False
    line = proposed["line"]
    start, end = _field(before, line)
    left, right = _field(after, line)
    if before.text[:start] != after.text[:left] or before.text[end:] != after.text[right:]:
        return False
    original = before.data["sampling"]["records"]
    current = after.data["sampling"]["records"]
    if (len(current) < len(original) or any("after" not in step for step in current)
            or current[:len(original)-1] != original[:-1]):
        return False
    old, new = original[-1], current[len(original)-1]
    if (old["before"] != new["before"] or new["operation"] != "narrow"
            or new["span"]["line"] != line):
        return False
    submit = new["event"]["submit"]
    return (submit["ticket"] == old["event"]["submit"]["ticket"]
            and submit["work"] == {"narrow": {"retained": proposed["keep"]}})
