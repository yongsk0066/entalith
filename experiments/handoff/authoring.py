"""Give the 0.9.0 author a scripted model edit and use the current receiver."""
from __future__ import annotations

import argparse
from itertools import zip_longest
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workflow import CASES, CLI, HERE, ROOT, digest, inputs, invoke, require


def draft(old, base, current):
    """An external edit for these four exact single-branch layouts, independent of refresh."""
    def split(path):
        goal = json.loads(path.read_bytes())
        branch, = goal["branches"]
        epoch = goal.pop("epoch")
        rows = list(zip(branch.pop("equations"), branch.pop("rhs"), strict=True))
        return goal, epoch, rows

    def lines(rows):
        return "".join(f"  equation {mask} = {bit};\n" for mask, bit in rows)

    before, epoch, saved = split(base)
    after, revised, rows = split(current)
    require(before == after and len(rows) <= len(saved), "outside the four controls")
    source = old.read_text(encoding="ascii")
    require(source.count(lines(saved)) == 1 and source.count(f" at {epoch}") == 2, "layout changed")
    body = source.replace(lines(saved), lines(rows)).replace(f" at {epoch}", f" at {revised}")
    if len(rows) < len(saved):
        body = re.sub(r"  mix ([01]+);", lambda m: "  mix " + m[1][:len(rows)] + ";", body)
    changed = sum(x != y for x, y in zip_longest(saved, rows))
    return body, (changed, epoch != revised)


def run_case(prior, prepared, home, name, reference):
    old, base, current, source, packet = inputs(name, home)
    for path in (old, base, current):
        require(path.read_bytes() == (prior / path.relative_to(ROOT)).read_bytes(), name)

    def repair(code, model, *extra):
        process = subprocess.run(
            [prior / "bin/entalith-repair", model, "--generate", "--previous", old,
             "--previous-expect", base, "--expect", current, "--prepared", prepared,
             "--json", *extra], capture_output=True, timeout=120)
        row = json.loads(process.stdout)
        require(process.returncode == row["code"] == code and row["approved"] is False, row)
        return row

    refused = repair(3, old)
    require(not refused["proposals"] and refused["notes"] == [
        "match both saved models to their independent observation goals first"], refused)
    model = home / (name + "-draft.ent")
    text, count = draft(old, base, current)
    model.write_text(text, encoding="ascii")
    claim = []
    if name.endswith("-two"):
        require(repair(0, model, "--counterexample", source)["written"] == "conflict", name)
        claim = ["--claim", "conflict"]
    else:
        item, = repair(0, model)["proposals"]
        require(repair(0, model, "--choose", item["id"], "--out", source)["selected"] == item["id"], name)

    issue = invoke(0, prior / "bin/entalith", "verify", source, "--expect", current, *claim, "--bundle", packet)
    audit = invoke(0, CLI, "audit", packet, "--source", source, "--expect", current, *claim)
    require(issue["source_sha256"] == digest(source.read_bytes())
            and issue["bundle_sha256"] == digest(packet.read_bytes())
            and issue == reference["issue"] and audit == reference["audit"], name)
    print(name, count, issue["source_sha256"], audit["bundle_sha256"], flush=True)
    return count


def run(prior, prepared, home):
    reference = json.loads((HERE / "workflow.json").read_bytes())
    changes = [run_case(prior, prepared, home, name, reference[name]) for name in CASES]
    require(changes == [(4, True), (2, True), (7, False), (3, False)], "changed benchmark")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--prepared", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        run(args.prior.resolve(), args.prepared.resolve(), Path(tmp))
