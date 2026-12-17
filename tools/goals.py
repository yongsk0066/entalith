"""Decode independent challenges. This module never reads the proof language."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Self

from replay import Review, ReviewError, bounded_read, digest

GOAL_LIMIT = 65_536
RECORD_LIMIT = 256
OBSERVATION = "entalith.observation/1"
CHANGE = "entalith.change/1"
CLAIMS = {
    "preserve": "A unique public reading under the current observation, using the earlier theorem.",
    "different": "One feasible reading contradicts the required answer. No claim of ambiguity.",
    "conflict": "Two feasible inputs give different public readings. No unique answer exists.",
    "empty": "The selected equations have no permitted input. No answer can be recovered.",
}
REVIEWED = "entalith.reviewed/1"
WASM = "entalith.wasm/1"
SAMPLING = "entalith.sampling/1"
CODEBOOK = "entalith.codebook/1"
ADDRESS = "entalith.address/1"
IMAGE_LIMIT = 1024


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


def decode(data: bytes, *, encoding: str = "ascii") -> dict:
    try:
        value = json.loads(data.decode(encoding), object_pairs_hook=_object,
                           parse_float=_reject, parse_constant=_reject)
    except RecursionError as exc:
        raise ValueError("JSON nesting limit exceeded") from exc
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def fields(obj, expected: set[str], context: str) -> None:
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError(f"{context} requires exactly {', '.join(sorted(expected))}")


def number(value, context: str, low=0, high=2**32 - 1) -> int:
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
    epoch = number(obj["epoch"], "epoch")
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
        branch = number(b["id"], f"{context}.id")
        if branch in seen:
            raise ValueError(f"duplicate branch identifier {branch}")
        seen.add(branch)
        inputs = number(b["inputs"], f"{context}.inputs", 1, 32)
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


def _image(obj: dict, schema: str) -> None:
    if obj["format"] != schema or obj["abi"] != "i32_i32_to_i32":
        raise ValueError(f"expected {schema} with ABI i32_i32_to_i32")
    for key in (("build", "export") if schema == WASM else ("export",)):
        if type(obj[key]) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", obj[key]):
            raise ValueError(f"{key} needs an ASCII identifier of at most 64 characters")
    if obj["export"] == "memory":
        raise ValueError("memory is reserved for the memory export")
    sha = obj["image_sha256"]
    if type(sha) is not str or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("expected a lowercase SHA-256 for image_sha256")


def invocation(obj: dict) -> dict:
    fields(obj, {"format", "abi", "build", "export", "image_sha256", "events"}, "invocation")
    _image(obj, WASM)
    if type(obj["events"]) is not list or not 1 <= len(obj["events"]) <= 16:
        raise ValueError("expected 1..16 events")

    # Different encodings in the independent JSON and the source. Field
    # names here are the wire protocol of the fixed Lean constructors.
    word = 2**32 - 1
    shapes = {
        "call": (("x", word), ("y", word), ("value", word)),
        "trap": (("x", word), ("y", word)),
        "write": (("addr", word), ("value", 255)),
        "byte": (("addr", word), ("value", 255)),
        "grow": (("pages", 65536),),
        "pages": (("count", 65536),),
    }
    events = []
    for i, row in enumerate(obj["events"]):
        if type(row) is not list or not row or type(row[0]) is not str or row[0] not in shapes:
            raise ValueError(f"unknown event at events[{i}]")
        key, *args = row
        if len(args) != len(shapes[key]):
            raise ValueError(f"wrong argument count at events[{i}]")
        values = {k: number(v, f"events[{i}].{k}", high=bound)
                  for v, (k, bound) in zip(args, shapes[key], strict=True)}
        events.append({key: values})
    if not any("call" in e or "trap" in e for e in events):
        raise ValueError("an invocation goal needs a call or trap")
    return {"name": obj["export"], "build": obj["build"], "events": events}


def _pair(row, field: str) -> tuple[int, int]:
    pair = row[field]
    if type(pair) is not list or len(pair) != 2:
        raise ValueError(f"{field} requires two entries")
    return number(pair[0], field), number(pair[1], field)


def _byte(value) -> int:
    if type(value) is not str or not re.fullmatch("[0-9a-f]{2}", value):
        raise ValueError("expected a byte in two lowercase hexadecimal digits")
    return int(value, 16)


def sampling(obj: dict) -> dict:
    fields(obj, {"format", "abi", "image_sha256", "export", "epoch", "observed",
                 "worlds", "credits", "decision"}, "sampling")
    _image(obj, SAMPLING)
    epoch = number(obj["epoch"], "epoch")
    lo, hi = _pair(obj, "observed")
    budget = number(obj["credits"], "credits")
    answer = obj["decision"]
    if type(answer) is dict:
        fields(answer, {"unique"}, "decision")
        answer = {"unique": {"byte": _byte(answer["unique"])}}
    elif answer not in ("conflict", "inconsistent"):
        raise ValueError("expected a unique byte, conflict or inconsistent")
    if type(obj["worlds"]) is not list or not 1 <= len(obj["worlds"]) <= 16:
        raise ValueError("expected 1..16 candidate worlds")
    worlds = []
    # Leave the measurement domain, calibration and ID uniqueness to the
    # kernel. Out-of-domain candidates must never silently disappear.
    for i, row in enumerate(obj["worlds"]):
        fields(row, {"id", "taps", "ideal", "byte"}, f"worlds[{i}]")
        x, y = _pair(row, "taps")
        u, v = _pair(row, "ideal")
        worlds.append({"epoch": epoch, "id": number(row["id"], "id"), "byte": _byte(row["byte"]),
                       "taps": {"x": x, "y": y, "u": u, "v": v}})
    return {"name": obj["export"], "answer": answer, "budget": budget,
            "scene": {"epoch": epoch, "band": {"lo": lo, "hi": hi}, "worlds": worlds}}


@dataclass(frozen=True, slots=True, init=False)
class DataGoal:
    """One validated value. Every view, including the Lean model, is disposable."""

    _encoded: bytes
    raw: bytes = field(compare=False, repr=False)

    def __init__(self, description: dict):
        encoded = canonical(description)
        if len(encoded) > GOAL_LIMIT:
            raise ValueError(f"goal exceeds {GOAL_LIMIT} bytes")
        object.__setattr__(self, "_encoded", encoded)
        object.__setattr__(self, "raw", encoded)
        # Validate the exact bytes that will be identified, before returning.
        self._model()

    @property
    def description(self) -> dict:
        return decode(self._encoded)

    def _model(self) -> dict | None:
        raise NotImplementedError

    @property
    def expected(self) -> dict | None:
        return self._model()

    @classmethod
    def from_file(cls, data: bytes, *, schema: str | None = None) -> Self:
        if len(data) > GOAL_LIMIT:
            raise ValueError(f"goal exceeds {GOAL_LIMIT} bytes")
        description = decode(data)
        # A project fixes the schema before reading the fields of any
        # root. A single-file caller can instead select it from the file.
        if schema is not None and description.get("format") != schema:
            raise ValueError(f"expected goal format {schema} for the selected profile")
        if description.get("format") == CHANGE:
            raise ValueError("select --claim separately from the observation goal")
        goal = cls(description)
        object.__setattr__(goal, "raw", bytes(data))
        if goal.expected is None:
            raise ValueError("select a registered challenge by name")
        return goal

    @property
    def identity(self) -> str:
        return digest(self._encoded)

    def match(self, schema: str, reply: dict) -> None:
        if (self.description["format"] != schema or reply.get("canonical") != self._encoded.decode("ascii")
                or canonical(reply.get("target")) != canonical(self.expected)):
            raise ReviewError(f"independent {schema} decoders disagree")


class Goal(DataGoal):
    """Single-file goal family. Project-only profiles have their own decoders."""

    __slots__ = ("questions",)

    def assess(self, kind: str, previous: Goal | None = None) -> Goal:
        if (kind not in CLAIMS or self.description["format"] != OBSERVATION
                or (previous is not None and previous.description["format"] != OBSERVATION)
                or (kind == "preserve") != (previous is not None)):
            raise ValueError("select an observation and supply a previous observation only for preserve")
        result = Goal(dict(format=CHANGE, kind=kind, current=self.description,
                           previous=previous.description if previous else None))
        object.__setattr__(result, "questions", (self, previous))
        return result

    def _model(self) -> dict | None:
        obj = self.description
        if obj.get("format") == CHANGE:
            fields(obj, {"format", "kind", "current", "previous"}, "change")
            kind = obj["kind"]
            if (type(kind) is not str or kind not in CLAIMS
                    or (kind == "preserve") != (obj["previous"] is not None)):
                raise ValueError("unsupported observation claim or wrong number of goals")
            current = observation(obj["current"])
            previous = observation(obj["previous"]) if kind == "preserve" else None
            if previous is not None:
                if any(len(t["branches"]) != 1 for t in (current, previous)):
                    raise ValueError("transport requires one branch per model")
                if any(current[key] != previous[key] for key in ("width", "answer")):
                    raise ValueError("the public answers or widths differ")
            return dict(kind=kind, current=current, previous=previous)
        if obj.get("format") == REVIEWED:
            fields(obj, {"format", "challenge"}, "reviewed goal")
            if not isinstance(obj["challenge"], str):
                raise ValueError("expected a registered challenge name")
            return None
        if obj.get("format") == ADDRESS:
            raise ValueError("address goals require project or audit-project with independent roots")
        if obj.get("format") == CODEBOOK:
            raise ValueError("codebook goals require project or audit-project with independent roots")
        if obj.get("format") == SAMPLING:
            return sampling(obj)
        return invocation(obj) if obj.get("format") == WASM else observation(obj)

    @classmethod
    def select(cls, review: Review, selector: str) -> Goal:
        if selector in review.challenges:
            return cls({"format": REVIEWED, "challenge": selector})
        if not selector.endswith(".json"):
            raise ValueError("expected a registered challenge name or a goal .json file")
        return cls.from_file(bounded_read(Path(selector), "goal", GOAL_LIMIT))

    @property
    def wasm(self) -> bool:
        return self.description["format"] == WASM

    @property
    def sampling(self) -> bool:
        return self.description["format"] == SAMPLING

    @property
    def uses_image(self) -> bool:
        return self.wasm or self.sampling

    @property
    def target(self) -> str:
        if self.description["format"] == CHANGE:
            return "change"
        if self.uses_image:
            return "wasm" if self.wasm else "sampling"
        return self.description.get("challenge", "observation")

    def scope(self, review: Review) -> str:
        if self.description["format"] == CHANGE:
            return CLAIMS[self.description["kind"]] + " Limited to the selected models and epochs."
        if self.expected is None:
            return review.challenges[self.target]["scope"]
        if self.sampling:
            return ("The selected Wasm sampler and declared alternatives at this exposure. "
                    "Credits count reservations on the scheduled route. Coverage of the "
                    "physical scene and elapsed time are outside the claim.")
        if self.wasm:
            return ("One finite trace from a fresh instance in the supported Wasm fragment. "
                    "Growth is assumed successful. The build label does not prove provenance.")
        return ("All binary solutions in the declared branches at the selected epoch. "
                "The model assumes these alternatives cover the intended cases.")

    def match_observation(self, reply: dict) -> None:
        self.match(OBSERVATION, reply)

    def request(self, review: Review, source: str, artifact: bytes | None, *, check: bool) -> dict:
        if self.expected is None:
            req = review.request(self.target, source, artifact)
            req["subject"] = {"reviewed": {"artifact": req.pop("artifact")}}
        elif self.description["format"] == CHANGE:
            if artifact is not None or not hasattr(self, "questions"):
                raise ValueError("select change goals independently without an artifact")
            current, previous = self.questions
            data = decode(source.encode("ascii"))
            if (data.get("goal_sha256") != current.identity or
                    (previous is not None and data.get("previous_goal_sha256") != previous.identity)):
                raise ReviewError("change evidence refers to a different question")
            if data.get("kind") != self.description["kind"]:
                raise ReviewError("evidence differs from the selected claim")
            profile = review.profiles.select(self.target, CHANGE)
            req = {"review": profile.interpretation(), "plan": source, "subject": {"change": {"target": self.expected}}}
        elif self.uses_image:
            if artifact is None or not 1 <= len(artifact) <= IMAGE_LIMIT:
                raise ValueError(f"{self.target} requires --artifact with 1..{IMAGE_LIMIT} bytes")
            if digest(artifact) != self.description["image_sha256"]:
                raise ReviewError("artifact differs from the goal SHA-256")
            profile = review.profiles.select(self.target, self.description["format"])
            data = {"target": self.expected, "image": list(artifact)}
            req = {"review": profile.interpretation(),
                   "plan": source, "subject": {self.target: {"input": data}}}
        else:
            if artifact is not None:
                raise ValueError("observation goals have no executable image")
            profile = review.profiles.select(self.target, OBSERVATION)
            req = {"review": profile.interpretation(),
                   "plan": source, "subject": {"affine": {"target": self.expected}}}
        # Spell out defaults so the entire decoded Lean request can be
        # compared canonically even for rejected and incomplete sources.
        req["review"].setdefault("image", None)
        return {**req, "typesOnly": check}
