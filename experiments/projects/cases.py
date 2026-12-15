"""Independent edits of one board. Every expected status is fixed before replay."""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from goals import Goal, canonical, decode
from project_files import Project, Selection


@dataclass(frozen=True)
class Case:
    label: str
    selected: Selection
    project: Project
    affected: str
    codes: str
    reason: str


def change(s, before, after):
    if s.count(before) != 1:
        raise ValueError(f"expected exactly one {before!r}")
    return s.replace(before, after)


def cases():
    selected = Selection.read(ROOT / "goals/board/roots.json")
    source = Project.read(ROOT / "contracts/board/project.json", selected)
    b, a, s, p = source.sources
    alarm, service, pulse = (r.goal.description for r in selected.roots)

    def case(label, affected="", codes="0000", reason="", *, board=b, first=a, second=s,
             third=p, goals=None, manifest=source.manifest):
        roots = tuple(replace(r, goal=Goal(g)) for r, g in zip(
            selected.roots, goals or (alarm, service, pulse), strict=True))
        example = Project.unpack(dict(manifest=manifest.decode(), sources=[board, first, second, third]),
                                 selected)
        return Case(label, replace(selected, roots=roots), example, affected, codes, reason)

    yield case("original")
    yield case("comment", board="-- flags from a single source\n" + b)
    yield case("move", first=a.replace("\n", "\r\n"), second=s.replace("  ", "\t"))
    # 11 xor 1 on the raw pair gives 1. Projecting just the second flag gives 0.
    changed = change(a, "observe 11", "observe 01")
    other = change(changed, "bits 1", "bits 0")
    other_goal = dict(alarm, answer="0", branches=[dict(alarm["branches"][0], observe=["01"])])
    yield case("alarm", "A", first=other, goals=(other_goal, service, pulse))
    yield case("unreviewed", "A", "0100", "observation row 0 differs", first=changed)
    yield case("heartbeat", "P", third=change(p, "at 6", "at 7"),
               goals=(alarm, service, dict(pulse, epoch=7)))
    alternate = change(change(b, "bits 11", "bits 01"), "observe 10 xor 0", "observe 10 xor 1")
    yield case("local-view", "B", board=alternate)
    explicit = change(b, "claim reading using infer(pair);", """certificate chosen for pair at 42 gives 11 {
  witness 1000;
  mix 11;
  mix 01;
}

claim reading using factor(chosen);""")
    yield case("replace", "BAS", board=explicit)
    yield case("witness", "BAS", "1110", "witness does not satisfy",
               board=change(explicit, "witness 1000", "witness 0000"))
    yield case("row", "BAS", "1110", "mix does not reconstruct",
               board=change(explicit, "mix 01", "mix 10"))
    yield case("delete", "BAS", "3110", "earlier proof reading",
               board=change(b, "claim reading using infer(pair);", ""))
    yield case("rename", "BAS", "3110", "missing export reading", board=b.replace("reading", "native"))
    manifest = decode(source.manifest)
    manifest["modules"][0]["exports"] = []
    yield case("private", "BAS", "0110", "missing checked export Board.reading",
               manifest=canonical(manifest))
    yield case("shadow", "A", "0300", "duplicate name pair", first=change(a, "claim flags", "claim pair"))
    yield case("unknown-module", "A", "0300", "earlier module Missing",
               first=change(a, "Board,", "Missing,"))
    yield case("unknown-label", "A", "0100", "missing checked export Board.missing",
               first=change(a, "reading,", "missing,"))
    different = dict(alarm, branches=[dict(alarm["branches"][0], id=30)])
    yield case("same-answer", "A", "0100", "does not prove the projection",
               first=change(a, "id 3", "id 30"), goals=(different, service, pulse))
    next_board = change(b, "at 42", "at 43")
    yield case("stale", "BAS", "0110", "does not prove the projection", board=next_board)
    yield case("projection", "BAS", "2110", "projection row 0 is not determined",
               board=change(b, "1111 xor", "1110 xor"))
    yield case("advance", "BAS", board=next_board,
               first=change(a, "at 42", "at 43"), second=change(s, "at 42", "at 43"),
               goals=(dict(alarm, epoch=43), dict(service, epoch=43), pulse))
    extended = change(a, "claim flags", """branch backup id 8 inputs 1 {
  equation 1 = 1;
  project 1 xor 0;
  observe 1 xor 0;
}

claim flags""")
    extended = change(extended, "compose result using agree(signal);", """claim extra using infer(backup);
bridge known using observe(extra);
compose result using agree(signal, known);""")
    extra = dict(id=8, inputs=1, equations=["1"], rhs="1", project=["1"],
                 offset="0", observe=["1"], bias="0")
    two = dict(alarm, branches=alarm["branches"] + [extra])
    yield case("add", "A", first=extended, goals=(two, service, pulse))
    yield case("reverse", "A", "0100", "agree.pair requires", goals=(two, service, pulse),
               first=change(extended, "signal, known", "known, signal"))
    yield case("cycle", "BAS", "3110", "earlier module Alarm",
               board=change(b, "infer(pair)", "borrow(Alarm, flags, pair)"))
    yield case("forward", "A", "0300", "earlier module Service", first=change(a, "Board,", "Service,"))
    yield case("wrong-contract", "A", "0100", "expected contract alarm",
               first=change(a, "contract alarm", "contract spoof"))
    yield case("wrong-module", "A", "0100", "expected module Alarm",
               first=change(a, "module Alarm", "module Board"))
    yield case("wrong-kind", "BAS", "3110", "requires a projection claim",
               board=b.replace("reading", "raw").replace("both", "reading"))
    yield case("unbound", "A", "0300", "unknown branch unknown",
               first=change(a, "reading, pair", "reading, unknown"))
    yield case("orphan", "A", "0300", "unreachable step", first=change(
        a, "compose result", "bridge unused using observe(flags);\ncompose result"))
    # Export the checked import again without giving it a new proof.
    chain = decode(source.manifest)
    chain["modules"][1]["exports"] = ["flags"]
    yield case("relay", "AS", second=change(s, "Board, reading", "Alarm, flags"),
               manifest=canonical(chain))
    yield case("chain-break", "BAS", "1110", "witness does not satisfy",
               board=change(explicit, "witness 1000", "witness 0000"),
               second=change(s, "Board, reading", "Alarm, flags"), manifest=canonical(chain))
