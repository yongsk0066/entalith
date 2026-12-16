"""Measure reviewer edits and replay a helper split under two file policies."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matrix import ROOT, HERE, Selection, Project, Submission, audit, build, canonical, issue, packet
from matrix import refused, require
from goals import decode
import project_files
from replay import ReviewError, digest


BASE = ("Board", "Alarm", "Service", "Pulse")
CLOCK = BASE + ("Clock",)
TIMER = BASE + ("Timer",)
ROOTS = BASE[1:]


@dataclass(frozen=True)
class Layout:
    name: str
    order: tuple[str, ...]
    grant: tuple[str, ...]


SEQUENCE = [
    Layout("group", BASE, BASE),
    Layout("split", ("Board", "Clock", "Alarm", "Service", "Pulse"), CLOCK),
    Layout("move", ("Board", "Alarm", "Service", "Clock", "Pulse"), CLOCK),
    Layout("independent", ("Clock", "Pulse", "Board", "Alarm", "Service"), CLOCK),
    Layout("merge", BASE, CLOCK),
    Layout("again", ("Board", "Clock", "Alarm", "Service", "Pulse"), CLOCK),
    Layout("rename", ("Board", "Timer", "Alarm", "Service", "Pulse"), TIMER),
]


def write(path, obj):
    path.write_bytes(canonical(obj) + b"\n")


def prepare(home):
    author = home / "project.json"
    exact = home / "review" / "roots.json"
    scoped = exact.with_name("scoped.json")
    shutil.copytree(ROOT / "contracts/group", home, dirs_exist_ok=True)
    shutil.copytree(ROOT / "goals/board", exact.parent)
    choice = decode(exact.read_bytes())
    write(scoped, dict(format="entalith.roots/2", profile=choice["profile"], roots=choice["roots"]))
    return author, exact, scoped


def supply(author, order):
    template = ROOT / "contracts/group"
    modules = {m["name"]: m for m in decode((template / "project.json").read_bytes())["modules"]}
    board = (template / "Board.ent").read_text()
    pulse = (template / "Pulse.ent").read_text()
    for helper in ("Clock", "Timer"):
        if helper in order:
            first, clock = board.split("branch clock")
            branch, claims = clock.split("claim reading")
            reading, heartbeat = claims.split("claim heartbeat")
            board = first + "claim reading" + reading.rstrip() + "\n"
            source = f"module {helper};\nimport affine;\ncontract time = projections;\n\n"
            author.with_name(helper + ".ent").write_text(source + "branch clock" + branch + "claim heartbeat" + heartbeat)
            pulse = pulse.replace("Board,", helper + ",")
            modules["Board"]["exports"] = ["reading"]
            modules[helper] = dict(name=helper, exports=["heartbeat"])
    author.with_name("Board.ent").write_text(board)
    author.with_name("Pulse.ent").write_text(pulse)
    write(author, dict(format="entalith.project/1", modules=[modules.get(n, dict(name=n, exports=[])) for n in order]))


def reads(path, names):
    write(path.with_name("reads.scope.json"), dict(format="entalith.reads/1", modules=list(names)))


def pinned(path, order):
    write(path, dict(decode(path.read_bytes()), modules=list(order)))
    return Selection.read(path)


def captured(author, selected, allowed):
    with patch.object(project_files, "regular_bytes", wraps=project_files.regular_bytes) as reader:
        try:
            result = Project.read(author, selected)
        except ReviewError:
            require(allowed is None and reader.call_count == 1, reader.call_args_list)
            return None
        observed = [call.args[0] for call in reader.call_args_list]
        require(allowed is not None and observed == [author.name, *(n + ".ent" for n in allowed)], observed)
        return result


def pilot_gate(order, grant):
    # Compare prospective acquisition only. The old reader still requires a
    # separately supplied exact list for every successful proof.
    return (set(ROOTS) <= set(order) <= set(grant) and
            len({n.lower() for n in order}) == len(order))


def measure(ws, root, pilot):
    source, exact, scoped = prepare(root)
    rows, packets = [], []
    old = None
    for layout in SEQUENCE:
        order, grant = layout.order, layout.grant
        supply(source, order)
        changed = old is not None and order != old.order
        extended = old is not None and grant != old.grant
        if old:
            if changed:
                captured(source, Selection.read(exact), None)
            require(pilot_gate(order, old.grant) != extended, layout.name)
            if not pilot:
                captured(source, Selection.read(scoped), None if extended else order)
        approved = pinned(exact, order)
        submitted = captured(source, approved, order)
        report, _, data = issue(ws, Submission(approved, submitted))
        require(report["approved"], layout.name)
        packets.append((approved, submitted, data))
        require(pilot_gate(order, grant), layout.name)
        row = dict(layout=layout.name, sources=len(order), ordered_edit=int(changed),
                   set_edit=int(extended), extra_permitted=sorted(set(grant) - set(order)),
                   goal_hashes=[r.goal.identity for r in approved.roots])
        if rows:
            require(rows[0]["goal_hashes"] == row["goal_hashes"], "changed question")
        if not pilot:
            reads(scoped, grant)
            selected = Selection.read(scoped)
            result = captured(source, selected, order)
            require(result == submitted, "capture drift")
            proposed, _, handoff = issue(ws, Submission(selected, result))
            require(proposed["approved"] and proposed["modules"] == report["modules"], "changed evidence")
            row.update(root=proposed["roots_sha256"], scope=proposed["reads_sha256"],
                       selection=selected.identity, packet=digest(handoff))
            if rows:
                require(row["root"] == rows[0]["root"], "changed root identity")
                _, _, last = packets[-2]
                reason = "independent root" if extended else "supplied project"
                refused(packet.for_audit, reason, last, ws.review, selected, result)
            packets.append((selected, result, handoff))
            reads(scoped, reversed(grant))
            require(Selection.read(scoped) == selected, "scope ordering mattered")
        rows.append(row)
        old = layout
    return rows, packets


def controls(ws, root, pilot):
    source, exact, scoped = prepare(root)
    reads(scoped, CLOCK)
    denied = [
        ("unapproved", BASE + ("Hidden",)),
        ("missing root", BASE[:-1]),
        ("duplicate", BASE + ("Board",)),
        ("ambiguous", BASE + ("BOARD",)),
    ]
    selected = Selection.read(exact if pilot else scoped)
    for label, order in denied:
        supply(source, order)
        require(not pilot_gate(order, CLOCK), label)
        captured(source, selected, None)
    supply(source, BASE)
    unused = source.with_name("Clock.ent")
    unused.symlink_to(source)
    submitted = captured(source, selected, BASE)
    report, _, data = issue(ws, Submission(selected, submitted))
    require(report["approved"], "unused file")
    unused.unlink()
    if not pilot:
        reads(scoped, BASE)
        narrower = Selection.read(scoped)
        refused(packet.for_audit, "independent root", data, ws.review, narrower, submitted)
        require(narrower.identity != selected.identity, "scope dropped")
    broken = [
        ("forward", ("Pulse", "Clock", "Board", "Alarm", "Service"), "earlier module"),
        ("unreachable", CLOCK, "unreachable module"),
        ("failed helper", SEQUENCE[1].order, "not determined"),
    ]
    for label, order, reason in broken:
        supply(source, order)
        if label == "unreachable":
            shutil.copyfile(ROOT / "contracts/board/Pulse.ent", source.with_name("Pulse.ent"))
        if label == "failed helper":
            file = source.with_name("Clock.ent")
            file.write_text(file.read_text().replace("project 11", "project 10"))
        choice = pinned(exact, order) if pilot else selected
        item = Submission(choice, captured(source, choice, order))
        report, _, data = issue(ws, item)
        require(not report["approved"] and data is None and reason in report["reason"], report.get("first"))
        refused(packet.pack, "successful verification", choice, item.project, report)
    return [label for label, *_ in denied + broken]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="model permission sets on the ordered reader")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with build() as ws, tempfile.TemporaryDirectory() as home:
        rows, packets = measure(ws, Path(home) / "layouts", args.pilot)
        denied = controls(ws, Path(home) / "controls", args.pilot)
        summary = dict(review=ws.review.identity, pilot=args.pilot, edits=rows, denied=denied,
                       audited=len(packets))
    audit(packets)
    encoded = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    if args.out:
        with args.out.open("x") as dest:
            dest.write(encoded)
    else:
        record = HERE / ("scope-pilot.json" if args.pilot else "scope.json")
        require(record.read_text() == encoded, "different scope results")
    print("ordered edits", sum(r["ordered_edit"] for r in rows),
          "set edits", sum(r["set_edit"] for r in rows), "audited", len(packets), "refusals", denied)


if __name__ == "__main__":
    main()
