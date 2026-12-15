"""Frozen task inputs and prescribed reference edits, independent of the repair engine."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "experiments/editor"), str(ROOT / "tests")]
from client import neighbor
from observation_oracle import outcomes
from reference import altered, checksum_source


@dataclass(frozen=True)
class Task:
    name: str
    initial: str
    goal: bytes | None
    manual: str | None
    route: str | None
    starts: str
    image: bytes | None = None


def contract(name):
    return (ROOT / f"contracts/{name}.ent").read_bytes().decode("ascii")


def model(name):
    return (ROOT / f"goals/{name}.json").read_bytes()


def tasks():
    paused = contract("paused")
    cover = contract("covered").replace("claim b using right;",
        "-- B was suspended before a usable summary arrived.\nclaim b using right;")
    direct = (paused.replace("claim all using cover;\nclaim parts using split;\nclaim a using left;\n", "")
              .replace("compose answer using join(seen, real, all, parts, a);",
                       "compose world using lift(seen, real);\nclaim other using noRival;\n"
                       "compose answer using exclude(world, other);"))
    yield Task("cover", paused, None, cover, "join", "OPEN")
    yield Task("exclude", paused, None, direct, "exclude", "OPEN")
    yield Task("exposure", contract("stale"), None, contract("covered"), "join", "REJECTED")
    yield Task("undo", paused, None, cover, "join", "OPEN")
    yield Task("checksum", checksum_source("c800"), (ROOT / "experiments/checksum/seven.json").read_bytes(),
               checksum_source("a3ff"), "certificate", "REJECTED")
    recovery = contract("recovery")
    yield Task("factor", recovery.replace("mix 11;", "mix 01;", 1), model("recovery"),
               recovery, "certificate", "REJECTED")
    family = contract("family")
    missing = family.replace("certificate single for boardB at 42 observes 1 {\n  witness 011;\n  mix 1;\n}\n", "")
    yield Task("family", missing, model("telemetry"), family, "certificate", "OPEN")
    false = json.loads(model("telemetry"))
    false["answer"] = "0"
    if set(outcomes(false)) != {"1"}:
        raise AssertionError("the false bit is no longer ruled out by enumeration")
    yield Task("impossible", family.replace("bits 1 at", "bits 0 at"),
               json.dumps(false).encode(), None, None, "REJECTED")
    changed = neighbor()[:-1] + bytes([43])
    goal = altered(ROOT / "goals/neighbor.json", changed).encode()
    yield Task("behavior", contract("neighbor"), goal, None, None, "REJECTED", changed)


def replacement(task):
    if task.name != "behavior":
        raise ValueError("only the program change has a new claim")
    goal = json.loads(task.goal)
    goal["events"][0][-1] = 43
    return task.initial.replace("returns 42;", "returns 43;"), json.dumps(goal).encode()


def changes(before: str, after: str):
    """Record small, replayable replacements of half-open ranges of original lines."""
    a, b = before.splitlines(True), after.splitlines(True)
    return [[i, j, "".join(b[k:m])] for op, i, j, k, m in
            SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes() if op != "equal"]


def work(before: str, after: str):
    """One change for a substitution. Retain fixed context as alignment anchors."""
    a, b = before.splitlines(), after.splitlines()
    count = 0
    for op, i, j, k, m in SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op != "equal":
            count += max(sum(bool(x.strip()) for x in a[i:j]), sum(bool(x.strip()) for x in b[k:m]))
    return count
