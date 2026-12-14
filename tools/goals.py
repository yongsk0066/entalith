"""Decode independent challenges. This module never reads the proof language."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from replay import Review, bounded_read, digest

GOAL_LIMIT = 65_536
RECORD_LIMIT = 256
OBSERVATION = "entalith.observation/1"
REVIEWED = "entalith.reviewed/1"


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def _object(pairs: list) -> dict:
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError(f"duplicate JSON field {name[:60]!r}")
        obj[name] = value
    return obj


def _reject(token: str):
    raise ValueError(f"expected a JSON integer, received {token[:60]!r}")


def decode(data: bytes) -> dict:
    try:
        value = json.loads(data.decode("ascii"), object_pairs_hook=_object,
                           parse_float=_reject, parse_constant=_reject)
    except RecursionError as exc:
        raise ValueError("JSON nesting limit exceeded") from exc
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def fields(obj, expected: set[str], context: str) -> None:
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError(f"{context} requires exactly {', '.join(sorted(expected))}")


def _number(value, context: str, low=0, high=2**32 - 1) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{context} must be an integer in {low}..{high}")
    return value


def _bits(text, context: str, width: int) -> int:
    if type(text) is not str or len(text) != width or set(text) - {"0", "1"}:
        raise ValueError(f"{context} requires {width} literal bits")
    return int(text[::-1], 2)


def _rows(branch: dict, key: str, offset: str, width: int, context: str) -> dict:
    rows = branch[key]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
        raise ValueError(f"{context}.{key} needs 1..16 rows")
    masks = [_bits(row, f"{context}.{key}[{i}]", width) for i, row in enumerate(rows)]
    return {"rows": masks, "offset": _bits(branch[offset], f"{context}.{offset}", len(rows))}


def observation(obj: dict) -> dict:
    fields(obj, {"format", "epoch", "answer", "branches"}, "observation")
    if obj["format"] != OBSERVATION:
        raise ValueError(f"expected goal format {OBSERVATION}")
    epoch = _number(obj["epoch"], "epoch")
    if not isinstance(obj["answer"], str) or not 1 <= len(obj["answer"]) <= 16:
        raise ValueError("answer requires 1..16 bits")
    width = len(obj["answer"])
    answer = _bits(obj["answer"], "answer", width)
    if not isinstance(obj["branches"], list) or not 1 <= len(obj["branches"]) <= 8:
        raise ValueError("expected 1..8 branches")
    seen, branches = set(), []
    # Count a canonical family using one observation certificate per branch.
    # Any refutation is shorter. This is a shape bound, independent of proof.
    records = 5
    for i, b in enumerate(obj["branches"]):
        context = f"branches[{i}]"
        fields(b, {"id", "inputs", "equations", "rhs", "project", "offset", "observe", "bias"},
               context)
        branch = _number(b["id"], f"{context}.id")
        if branch in seen:
            raise ValueError(f"duplicate branch identifier {branch}")
        seen.add(branch)
        inputs = _number(b["inputs"], f"{context}.inputs", 1, 32)
        eq = _rows(b, "equations", "rhs", inputs, context)
        project = _rows(b, "project", "offset", inputs, context)
        view = _rows(b, "observe", "bias", len(project["rows"]), context)
        if len(view["rows"]) != width:
            raise ValueError(f"{context}.observe needs {width} rows")
        records += 5 + len(eq["rows"]) + len(project["rows"]) + 2 * width
        if records > RECORD_LIMIT:
            raise ValueError(f"model exceeds {RECORD_LIMIT} normalized records")
        source = {"epoch": epoch, "branch": branch, "inputs": inputs,
                  "equations": eq["rows"], "rhs": eq["offset"], "project": project}
        branches.append({"source": source, "view": view})
    return {"epoch": epoch, "width": width, "answer": answer, "branches": branches}


@dataclass(frozen=True)
class Goal:
    description: dict
    expected: dict | None

    @classmethod
    def select(cls, review: Review, selector: str) -> Goal:
        if selector in review.challenges:
            return cls({"format": REVIEWED, "challenge": selector}, None)
        if not selector.endswith(".json"):
            raise ValueError("expected a registered challenge name or an observation .json file")
        obj = decode(bounded_read(Path(selector), "goal", GOAL_LIMIT))
        return cls(obj, observation(obj))

    @property
    def identity(self) -> str:
        return digest(canonical(self.description))

    @property
    def target(self) -> str:
        return self.description.get("challenge", "observation")

    def scope(self, review: Review) -> str:
        if self.expected is None:
            return review.challenges[self.target]["scope"]
        return ("All binary solutions in the declared branches at the selected epoch. "
                "The model assumes these alternatives cover the intended cases.")

    def request(self, review: Review, source: str, artifact: bytes | None, *, check: bool) -> dict:
        if self.expected is None:
            req = review.request(self.target, source, artifact)
        else:
            if artifact is not None:
                raise ValueError("observation goals have no executable image")
            req = {"review": {"target": self.target, "moduleName": "library.binary.View",
                              "goal": "Entalith.Observation.Contract", "rules": [], "bindings": []},
                   "plan": source, "expected": self.expected, "artifact": None}
        return {**req, "typesOnly": check}
