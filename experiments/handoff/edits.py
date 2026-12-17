"""Independent selections for every row of the development change matrix."""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from experiments.application.registry.components import images
from experiments.sampling.fixtures import image
from goals import Goal, canonical
from repair.transport import propose
from replay import digest

APP = ROOT / "experiments/application"


@dataclass(frozen=True)
class Case:
    label: str
    change: int
    source: Path
    goal: Path
    expected: int = 0
    previous: str | None = None
    flags: tuple = ()
    # Project receipts use the complete selection, including the read scope.
    project: bool = False


def save(path, body):
    data = canonical(body) if isinstance(body, dict) else body.encode("ascii") if isinstance(body, str) else body
    with path.open("xb") as stream:
        stream.write(data)
    return path


def edit(path, old, new):
    text = path.read_text("utf-8")
    if text.count(old) != 1:
        raise ValueError((path, old))
    return text.replace(old, new)


def binary(folder):
    def make(label, number, masks, weights, before=None, *, word="10", view="10"):
        rows = [("10", "1"), ("00", "0"), ("10", "1"), ("01", "0"), ("01", "1")]
        eq = [rows[i] for i in masks]
        obs = dict(id=0, inputs=2, equations=[m for m, _ in eq], rhs="".join(b for _, b in eq),
                   project=[view], offset="0", observe=["1"], bias="0")
        goal = dict(format="entalith.observation/1", epoch=1, answer="1", branches=[obs])
        plan = ["module Test;", "import affine;", "contract key = unique bits 1 at 1;",
                "branch record id 0 inputs 2 {", *(f"  equation {m} = {v};" for m, v in eq),
                f"  project {view} xor 0;", "  observe 1 xor 0;", "}",
                "certificate keyBit for record at 1 observes 1 {", f"  witness {word};",
                f"  mix {weights};", "}", "claim held using factor(keyBit);",
                "compose final using agree(held);", "conclude final;"]
        return Case(label, number, save(folder / (label + ".ent"), "\n".join(plan) + "\n"),
                    save(folder / (label + ".json"), goal), previous=before)

    wide = make("wide", 0, [0, 1, 2], "100")
    yield wide
    yield make("permute", 1, [1, 0, 2], "010", "wide")
    narrow = make("restrict", 2, [0, 1, 2, 3], "1000", "wide")
    yield narrow
    yield replace(wide, label="extend", change=3, previous="restrict")
    yield replace(wide, label="move", change=5, previous="wide",
                  source=save(folder / "move.ent", "-- same plan\n" + wide.source.read_text("ascii")))
    yield make("other-factor", 6, [0, 1, 2], "001", "wide")
    yield replace(make("bad-factor", 6, [0, 1, 2], "010", "wide"), expected=1)

    def relate(label, before, after, row):
        old, new = [Goal.from_file(c.goal.read_bytes()) for c in (before, after)]
        proof = propose(before.source.read_text("ascii"), old, new)
        return Case(label, row, save(folder / (label + ".json"), proof), after.goal,
                    flags=("--claim", "preserve", "--previous-expect", before.goal))

    yield relate("restriction-map", wide, narrow, 2)
    yield relate("extension-map", narrow, wide, 3)
    moved = make("swap-columns", 4, [4, 1, 4], "100", "wide", word="01", view="01")
    yield moved
    yield relate("reader-map", wide, moved, 4)
    literal = Case("literal", 0, APP / "submissions/registry-ent-base/proof.ent", APP / "registry/base/goal.json")
    yield literal
    reversed_bits = Case("overlap", 3, APP / "submissions/registry-ent-one/proof.ent",
                         APP / "registry/one/goal.json", previous="literal")
    yield reversed_bits
    yield relate("recode", literal, reversed_bits, 4)
    yield Case("conflict", 3, ROOT / "contracts/changes/registry-conflict.json", APP / "registry/two/goal.json",
               previous="literal", flags=("--claim", "conflict"))
    yield replace(literal, change=11, label="next-exposure", previous="literal",
                  source=save(folder / "epoch.ent", literal.source.read_text("ascii").replace("at 811", "at 812")),
                  goal=save(folder / "epoch.json", dict(json.loads(literal.goal.read_bytes()), epoch=812)))


def traces(folder):
    paths = {p.stem: p for p in images(folder)}
    original = ROOT / "contracts/filter/retain.ent"
    goal = ROOT / "goals/filter/retain.json"
    keep = Case("retain", 0, original, goal, flags=("--artifact", paths["retain"]))
    yield keep
    yield replace(keep, change=8, label="image", expected=1, previous="retain",
                  flags=("--artifact", paths["equal"]))
    expected = json.loads(goal.read_bytes())
    # A different ABI is outside the language. Keep this refusal separate from a false return.
    abi = save(folder / "abi.json", dict(expected, abi="i64_to_i64"))
    yield replace(keep, change=8, label="abi", goal=abi, expected=3)
    expected["events"][2][2] = 40
    memory = save(folder / "memory.json", expected)
    source = save(folder / "memory.ent", original.read_text("ascii").replace("byte 1 equals 39;",
                                                                          "byte 1 equals 40;", 1))
    yield replace(keep, change=8, label="memory", source=source, goal=memory, expected=1, previous="retain")

    src = ROOT / "contracts/sampling"
    questions = ROOT / "goals/sampling"
    data = save(folder / "sampler.wasm", image())
    screen = Case("loose", 9, src / "loose.ent", questions / "loose.json", 2, flags=("--artifact", data))
    yield screen
    yield replace(screen, label="directed", source=src / "directed.ent", expected=0)
    early = Case("early", 0, src / "early.ent", questions / "reader.json", flags=("--artifact", data))
    yield early
    q = json.loads(early.goal.read_bytes())
    for credits, status in ((7, 0), (3, 1)):
        label = f"credits-{credits}"
        source = save(folder / (label + ".ent"), edit(early.source, "credits 6", f"credits {credits}"))
        goal = save(folder / (label + ".json"), dict(q, credits=credits))
        yield Case(label, 10, source, goal, status, "early", early.flags)


def boards(folder):
    from shutil import copytree
    provider = ROOT / "contracts/board"
    base = Case("board", 0, provider / "project.json", ROOT / "goals/board/roots.json", project=True)
    yield base
    # The manifest must fail before trying to open an unauthorized source.
    outside = save(folder / "outside.json", edit(base.source, '"Board"', '"Unselected"'))
    yield replace(base, label="outside", change=7, source=outside, expected=1)
    malformed = save(folder / "malformed.json", b"{")
    yield replace(base, label="malformed", change=13, source=malformed, expected=3)
    for label, before, after, code in (
        ("helper", "claim reading using infer(pair);", """certificate chosen for pair at 42 gives 11 {
  witness 1000;
  mix 11;
  mix 01;
}
claim reading using factor(chosen);""", 0),
        ("missing", "claim reading using infer(pair);", "", 3),
        ("new-layout", "module Board;", "-- a new line\nmodule Board;", 0),
    ):
        path = folder / label
        copytree(provider, path)
        board = path / "Board.ent"
        board.write_text(edit(board, before, after), "ascii")
        yield replace(base, change=5 if label == "new-layout" else 7, label=label, expected=code,
                      previous=base.label, source=path / "project.json")


def reviewing(root, label):
    """Change only a private test installation. A new source requires a new review."""
    if label == "proof-body":
        file = "library/binary/View.lean"
        before = "exact (Bool.xor_assoc _ _ _).symm"
        after = "symm\n  exact Bool.xor_assoc _ _ _"
    elif label == "handler":
        file = "language/Affine.lean"
        before = "expected epoch {expected.epoch}, received {model.target.epoch}"
        after = "epoch mismatch {expected.epoch}, received {model.target.epoch}"
    elif label == "strict":
        file = "audit/Kernel.lean"
        before = "n != `propext && n != `Quot.sound"
        after = "n != `Quot.sound"
    else:
        raise ValueError(label)
    target = root / file
    lock = root / "review/inputs.toml"
    first = digest(target.read_bytes())
    target.write_text(edit(target, before, after), "utf-8")
    lock.write_text(edit(lock, first, digest(target.read_bytes())), "ascii")
