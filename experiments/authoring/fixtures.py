"""Fixed edits to paired source fixtures. No study file enters the product review."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from pathlib import Path

from contract_cases import contract, goal
from goals import Goal, observation

HERE = Path(__file__).resolve().parent


def change(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"expected one edit site for {before!r}")
    return text.replace(before, after)


@dataclass(frozen=True)
class Trial:
    name: str
    parent: str | None
    source: str
    direct: str
    target: Goal
    expected: str = "accept"

    def edit(self, name, expected="accept", **kw):
        return replace(self, name=name, parent=self.name, expected=expected, **kw)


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


def direct(name):
    return (HERE / f"{name}.lean").read_text()


def reader(review):
    g = goal(review, "reader17")
    proof = direct("Reader")
    tail = "join witness realizeLeft cover partition left right"
    paused = Trial("reader/paused", None, contract("paused"),
                   change(proof, tail, tail[:-6]), g, "open")
    yield paused
    yield paused.edit("reader/cover", source=contract("covered"), direct=proof)
    yield paused.edit("reader/exclude", source=contract("exclude"),
                      direct=change(proof, tail, "exclude feasible noRival"))
    yield paused.edit("reader/stale", "refuse", source=contract("stale"),
                      direct=change(proof, tail, tail[:-6] + " later"))


def standalone(review, name, second, cert, claim, first_label, last_label):
    g = goal(review, name)
    ent = contract(name)
    lean = direct(name.capitalize())
    single = deepcopy(g.description)
    single["branches"].pop()
    cut = ent.index(f"branch {second} ")
    start = ent.rfind("}\n", 0, cut) + 2
    first = ent[:start] + "\n" + ent[ent.index("certificate "):]
    first = first[:first.index(f"certificate {cert} ")] + "\n" + first[first.index("claim "):]
    first = first[:first.index(f"claim {claim} ")] + first[first.index("compose "):]
    first = change(first, f"agree({first_label}, {last_label})", f"agree({first_label})")
    base = "\n".join(row for row in lean.splitlines() if not row.startswith(
        (f"def {second} ", "def second ", "theorem b ", "theorem right "))) + "\n"
    base = change(base, "[first, second]", "[first]")
    base = change(base, "(cons _ _ _ _ _ right (nil _ _ _))", "(nil _ _ _)")
    one = Trial(f"{name}/one", None, first, base, Goal(single, observation(single)))
    yield one
    both = one.edit(f"{name}/two", source=ent, direct=lean, target=g)
    yield both
    old = g.description["epoch"]
    new = old + 1
    shifted = {**g.description, "epoch": new}
    later = Goal(shifted, observation(shifted))
    yield both.edit(f"{name}/old-root", "mismatch", target=later)
    stale = both.edit(f"{name}/old-evidence", "refuse", target=later,
                      source=change(ent, f"at {old};", f"at {new};"),
                      direct=change(lean, f"def epoch := {old}", f"def epoch := {new}"))
    yield stale
    yield stale.edit(f"{name}/renew", source=stale.source.replace(f"at {old} ", f"at {new} "),
                     direct=stale.direct.replace(f"⟨{old}, ", f"⟨{new}, "))
    if name != "recovery":
        return

    swapped = deepcopy(g.description)
    swapped["branches"][1]["observe"].reverse()
    same = both.edit("recovery/swap",
                     source=change(ent, "observe 10 xor 1;\n  observe 01 xor 1;",
                                   "observe 01 xor 1;\n  observe 10 xor 1;"),
                     direct=change(lean, "⟨east, ⟨[1, 2], 3⟩⟩", "⟨east, ⟨[2, 1], 3⟩⟩"),
                     target=Goal(swapped, observation(swapped)))
    yield same
    broken = deepcopy(swapped)
    broken["branches"][1]["bias"] = "01"
    changed = same.edit("recovery/change", "false",
                        source=change(same.source, "observe 01 xor 1;", "observe 01 xor 0;"),
                        direct=change(same.direct, "⟨east, ⟨[2, 1], 3⟩⟩", "⟨east, ⟨[2, 1], 2⟩⟩"),
                        target=Goal(broken, observation(broken)))
    yield changed
    yield changed.edit("recovery/restore", source=same.source, direct=same.direct, target=same.target)
    for word, number, outcome in (("101", 5, "refuse"), ("011", 6, "accept")):
        yield both.edit(f"recovery/witness-{word}", outcome,
                        source=change(ent, "witness 100", f"witness {word}"),
                        direct=change(lean, "17, 17, 1,", f"17, 17, {number},"))
    yield both.edit("recovery/reformat", source=ent.replace("  ", "\t"),
                    direct=lean.replace("  ", "    "))


def trials(review):
    yield from reader(review)
    yield from standalone(review, "recovery", "east", "r", "b", "left", "right")
    yield from standalone(review, "telemetry", "boardB", "single", "second", "pairAlarm", "lineAlarm")
