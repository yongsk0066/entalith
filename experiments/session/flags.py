"""Verify an observation at both source limits. Use only public commands and file formats."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dense import dense

CLI = HERE.parents[1] / "bin/entalith"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def value(s):
    return sum((char == "1") << i for i, char in enumerate(s))


def apply(rows, offset, x):
    return offset ^ sum(((row & x).bit_count() % 2) << i for i, row in enumerate(rows))


def enumerate_inputs(branch):
    # Each independent equation fixes one upper bit from the corresponding
    # lower bit, so the 65536 low halves enumerate every solution once.
    equations, project, observe = ([value(s) for s in branch[key]]
                                   for key in ("equations", "project", "observe"))
    rhs, offset, bias = (value(branch[key]) for key in ("rhs", "offset", "bias"))
    require(branch["inputs"] == 32 and equations == [(1 << i) | (1 << (i+16)) for i in range(16)],
            "unexpected equation family")
    projections, witnesses = set(), {}
    for low in range(65536):
        x = low | ((low ^ rhs) << 16)
        require(apply(equations, 0, x) == rhs, "infeasible input")
        state = apply(project, offset, x)
        projections.add(state)
        result = apply(observe, bias, state)
        witnesses.setdefault(format(result, "07b")[::-1], f"{x:08x}")
    return len(projections), witnesses


def files(folder):
    source, goal = dense()
    changed = deepcopy(goal)
    rows = changed["branches"][0]["project"]
    initial = rows[0]
    rows[0] = ("1" if initial[0] == "0" else "0") + initial[1:]
    edited = source.replace("project " + initial, "project " + rows[0], 1)
    require(sum(a != b for a, b in zip(edited, source, strict=True)) == 1, "edit size")
    for name, text, obj in (("flags", source, goal), ("changed", edited, changed)):
        (folder / f"{name}.ent").write_bytes(text.encode("ascii"))
        (folder / f"{name}.json").write_bytes(json.dumps(obj).encode("ascii"))
    values = [enumerate_inputs(b) for b in goal["branches"]]
    require(all(n == 128 and list(w) == [goal["answer"]] for n, w in values), "unexpected flag")
    _, counterexample = enumerate_inputs(changed["branches"][0])
    require(set(counterexample) == {"1010101", "0010101"}, "missing counterexample")
    return dict(branches=len(values), solutions=len(values)*65536, intermediate_per_branch=128,
                flag=goal["answer"], changed_branch_inputs=counterexample)


def run(folder):
    folder.mkdir()
    result = files(folder)
    commands = [dict(source=f"{name}.ent", expect=f"{name}.json", bundle=f"{name}.vproof")
                for name in ("flags", "changed")]
    wire = b"".join(json.dumps(row).encode() + b"\n" for row in commands)
    proc = subprocess.run([CLI, "session", "--json"], cwd=folder, input=wire,
                          capture_output=True, timeout=600)
    require(proc.returncode == 1, proc.stderr[-400:])
    first, second = map(json.loads, proc.stdout.splitlines())
    yes, no = first["report"], second["report"]
    require(yes["approved"] and yes["status"] == "ACCEPTED" and len(yes["checked"]) == 6, yes.get("reason"))
    require(not second["closed"] and not second["build"]["compiled"] and second["build"]["restored"],
            "expected a warm second verification")
    require(no["status"] == "REJECTED" and no["code"] == 1 and not no["approved"] and
            no["reason"] == "decoded0 mix does not reconstruct observation row 0 of codec0" and
            not (folder / "changed.vproof").exists(), no.get("reason"))
    path = folder / "flags.vproof"
    packet = path.read_bytes()
    require(sha256(packet).hexdigest() == yes["bundle_sha256"], "unexpected packet")
    for name, issued, expected in (("flags", yes, "AUDITED"), ("changed", no, "REJECTED")):
        proc = subprocess.run([CLI, "audit", path, "--expect", name+".json", "--source", name+".ent", "--json"],
                              cwd=folder, capture_output=True, timeout=420)
        report = json.loads(proc.stdout)
        require(report["status"] == expected and report["approved"] == (expected == "AUDITED")
                and report["code"] == proc.returncode == issued["code"], ("recipient", report.get("reason")))
        require(report["bundle_sha256"] == yes["bundle_sha256"], "audit read a different packet")
        for field in ("review_sha256", "source_sha256", "goal_sha256"):
            require(report[field] == issued[field], ("audit input", name, field))
        if name == "changed":
            require(report["reason"] == "bundled goal differs from the independent goal", report["reason"])
    result.update(review=yes["review_sha256"], inputs=yes["inputs_sha256"], changed_inputs=no["inputs_sha256"],
                  packet=yes["bundle_sha256"], size=len(packet), checked=len(yes["checked"]), axioms=yes["axioms"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = run(args.work.resolve())
    print(json.dumps(data, indent=2))
    if args.check:
        require(data == json.loads((HERE / "flags.json").read_bytes()), "flags record differs")
