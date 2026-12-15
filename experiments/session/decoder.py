"""Compare independent raw observation inputs, target fields and canonical byte strings."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import study
from dense import dense
from workload import ROOT, Review, canonical, digest, require
from goals import Goal
from replay import Workspace, installation


def records():
    text, large = dense()
    require(len(text) == 16384, "source limit")
    for path in sorted((ROOT / "goals").glob("*.json")):
        if json.loads(path.read_bytes())["format"] == "entalith.observation/1":
            yield path.stem, path.read_bytes(), True
    parity = json.loads((ROOT / "goals/parity.json").read_bytes())
    raw = canonical(parity)
    yield "canonical", raw, True
    yield "exact-size", raw.ljust(65536), True
    yield "oversize", raw.ljust(65537), False
    yield "maximum records", canonical(large), True
    extra = deepcopy(large)
    branch = extra["branches"][1]
    branch["project"].append("0"*32)
    branch["offset"] += "0"
    branch["observe"] = [s + "0" for s in branch["observe"]]
    yield "257 records", canonical(extra), False
    yield "eight branches", canonical(dict(parity, branches=[
        dict(parity["branches"][0], id=i) for i in range(8)])), True
    yield "duplicate id", canonical(dict(parity, branches=parity["branches"]*2)), False
    yield "no branches", canonical(dict(parity, branches=[])), False
    yield "too many branches", canonical(dict(parity, branches=[
        dict(parity["branches"][0], id=i) for i in range(9)])), False
    for n in range(1, 33):
        for width in (1, 7, 16):
            mask = ("1" + "0"*(n-1))
            row = dict(id=2**32-1, inputs=n, equations=[mask], rhs="0", project=[mask],
                       offset="0", observe=["1"]*width, bias="0"*width)
            value = dict(parity, branches=[row], epoch=4294967295, answer=("10010110"*2)[:width])
            yield f"shape {n} {width}", canonical(value), True
            yield f"wrong mask {n} {width}", canonical(dict(value, branches=[
                dict(row, equations=[mask+"1"])])), False
    for key in parity.keys():
        obj = dict(parity)
        del obj[key]
        yield "missing " + key, canonical(obj), False
    yield "extra field", canonical(dict(parity, surprise=1)), False
    base, = parity["branches"]
    for key in base.keys():
        obj = dict(base)
        del obj[key]
        yield "missing " + key, canonical(dict(parity, branches=[obj])), False
    changes = dict(id=[True, -1, 4294967296], inputs=[False, 0, 33], rhs=["", "00", "2"],
                   equations=[None, [], ["01"]*17], project=[["0"], []], observe=[["1"], ["00"]*2],
                   offset=["01a", "0"], bias=["3", "10"], extra=[[]])
    for key, values in changes.items():
        for index, value in enumerate(values):
            branch = {**base, key: value}
            yield f"bad {key} {index}", canonical(dict(parity, branches=[branch])), False
    for index, value in enumerate(["", "1"*17, "01", "2", False, 1]):
        yield f"answer {index}", canonical(dict(parity, answer=value)), False
    for token in (b"0", b"-0", b"4294967295", b"4294967296", b"-1", b"true", b"null", b"01",
                  b"1.0", b"1e0", b"1E+2", b"NaN", b"1e999999", b'"1"', b"-Infinity", b"+1"):
        yield token.decode(), raw.replace(b'"epoch":6', b'"epoch":'+token), token in (b"0", b"-0", b"4294967295")
    yield "escaped key", raw.replace(b"epoch", b"\\u0065poch"), True
    yield "escaped bit", raw.replace(b'"answer":"1"', b'"answer":"\\u0031"'), True
    yield "escaped duplicate", raw.replace(b"epoch", b'epoch":6,"\\u0065poch'), False
    yield "branch duplicate", raw.replace(b'"id":20', b'"id":21,"id":20'), False
    yield "invalid bytes", raw + b"\xff", False
    yield "trailing", raw + raw, False
    yield "unicode", raw.replace(b"epoch", "시점".encode()), False
    yield "deep", b"["*2000+b"]"*2000, False
    yield "long", raw.replace(b'"epoch":6', b'"epoch":'+b"1"*64000), False
    yield "whitespace", b"\t\r\n " + raw + b"\r\n", True


def match_result(label, goal, raw):
    result = json.loads(raw)
    require((result is None) == (goal is None), (label, "decoder disagreement"))
    if result is None:
        return "invalid"
    decoded = result["canonical"].encode("ascii")
    require(decoded == canonical(goal.description) and digest(decoded) == goal.identity, (label, "identity"))
    require(canonical(result["target"]) == canonical(goal.expected), (label, "target"))
    return "decoded"


def compare(ws):
    names, expected = [], []
    for index, (label, data, valid) in enumerate(records()):
        path = ws.work / f"q{index}.json"
        path.write_bytes(data)
        try:
            goal = Goal.select(ws.review, str(path))
        except ValueError:
            goal = None
        require(valid == (goal is not None), (label, "unexpected launcher decision"))
        names.append(path.name)
        expected.append((label, goal))
    lines = study(ws, "Raw", *names).splitlines()
    outcomes = Counter()
    for (label, goal), raw in zip(expected, lines, strict=True):
        outcomes[match_result(label, goal, raw)] += 1
    print("Observation decoder", len(lines), dict(outcomes))


def substitutions(ws):
    seed = canonical(json.loads((ROOT / "goals/parity.json").read_bytes()))
    path = ws.work / "seed.json"
    path.write_bytes(seed)
    lines = study(ws, "Raw", "--substitute", path.name).splitlines()
    require(len(lines) == 255 * len(seed) == 47175, "single-byte coverage")
    outcomes = Counter()
    identities = set()
    edits = ((i, b) for i, old in enumerate(seed) for b in range(256) if b != old)
    for (i, b), raw in zip(edits, lines, strict=True):
        try:
            goal = Goal.from_file(seed[:i] + bytes([b]) + seed[i+1:])
        except ValueError:
            goal = None
        outcomes[match_result((i, b), goal, raw)] += 1
        if goal is not None:
            identities.add(goal.identity)
    require(outcomes["decoded"] == 48, "expected 13 bits, 9 epoch edits and 26 identifier edits")
    require(len(identities) == 41, "expected equivalent spellings of identifiers 0 and 2")
    print("Single-byte substitutions", len(lines), dict(outcomes), len(identities), "identities")


if __name__ == "__main__":
    review = Review.load()
    with tempfile.TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        ws.stage("language.ObservationGoal")
        compare(ws)
        substitutions(ws)
