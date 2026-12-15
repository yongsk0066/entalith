"""Recover a three-bit field after an erasure, then drop one parity bit."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from observation_oracle import worlds


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def bits(n, width=3):
    return format(n, f"0{width}b")[::-1]


def goal(keep):
    """Encode each capture separately and compare all feasible inputs with byte arithmetic."""
    branches, flags = [], set()
    for index, helper, parity, invert, mask in [(11, 3, 6, 0, 7), (12, 7, 5, 7, keep)]:
        retained = [i for i in range(3) if mask & (1 << i)]
        equations = [bits((1 << i) | (256 << i), 11) for i in retained]
        equations.extend(bits(256 << i, 11) for i in range(3))
        rhs = "".join(bits(parity)[i] for i in retained) + bits(helper)
        branch = dict(id=index, inputs=11, equations=equations, rhs=rhs,
                      project=[bits(1 << i, 11) for i in range(3)], offset="000",
                      observe=["100", "010", "001"], bias=bits(invert))
        expected = {(bits(x, 8) + bits(helper), bits((x ^ invert) & 7))
                    for x in range(256) if (x ^ helper) & mask == parity & mask}
        actual = {(word, answer) for word, _, answer in worlds(branch)}
        require(expected == actual and len(actual) == (32 if mask == 7 else 64), index)
        flags.update(answer for _, answer in actual)
        branches.append(branch)
    require(flags == ({"101"} if keep == 7 else {"101", "100"}), flags)
    print("Second parity mask", keep, "possible field values", sorted(int(s[::-1], 2) for s in flags))
    return dict(format="entalith.observation/1", epoch=913, answer="101", branches=branches)


def invoke(program, code, *args):
    with tempfile.TemporaryDirectory() as outside:
        p = subprocess.run([sys.executable, "-ISB", program, *args, "--json"], cwd=outside,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=360)
    require(p.stdout, p.stderr[-500:])
    report = json.loads(p.stdout)
    approved = program.name == "entalith" and code == 0
    require(p.returncode == report["code"] == code and report["approved"] is approved, report)
    return report


def auditor(folder):
    """Stage only the review lock and the approved sources from the trusted checkout."""
    lock = "review/inputs.toml"
    files = tomllib.loads((ROOT / lock).read_text(encoding="utf-8"))["local"]
    for name in [lock, *files]:
        dest = folder / name
        require(dest.resolve().is_relative_to(folder), name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / name).read_bytes())
    return folder / "bin/entalith"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="new directory for the edited source and proof")
    parser.add_argument("--prepared", type=Path, required=True)
    args = parser.parse_args()
    folder = args.work.resolve()
    folder.mkdir()
    source = HERE / "stripe.ent"
    original = source.read_bytes()
    expected = folder / "flags.json"
    expected.write_text(json.dumps(goal(7), indent=2) + "\n")
    captured = expected.read_bytes()

    def propose(file, target, code, *extra):
        return invoke(ROOT / "bin/entalith-repair", code, file, "--expect", target,
                      "--prepared", args.prepared.resolve(), "--generate", *extra)

    verifier = ROOT / "bin/entalith"
    first = invoke(verifier, 1, "verify", source, "--expect", expected)
    require(first["status"] == "REJECTED" and first["line"] == 38, first)
    preview = propose(source, expected, 0)
    [option] = preview["proposals"]
    print(option["diff"])
    changed = folder / "fixed.ent"
    proposal = propose(source, expected, 0, "--choose", option["id"], "--out", changed)
    require(proposal["selected"] == option["id"] and source.read_bytes() == original and
            expected.read_bytes() == captured and not list(folder.glob("*.vproof")), "unexpected write")
    packet = folder / "flags.vproof"
    checked = invoke(verifier, 0, "verify", changed, "--expect", expected, "--bundle", packet)
    reader = auditor(folder / "reviewer")
    audited = invoke(reader, 0, "audit", packet, "--source", changed, "--expect", expected)
    require(checked["status"] == "ACCEPTED" and audited["status"] == "AUDITED"
            and audited["bundle_sha256"] == checked["bundle_sha256"]
            and option["proposed_sha256"] == checked["source_sha256"] == audited["source_sha256"]
            and first["goal_sha256"] == preview["goal_sha256"] == checked["goal_sha256"] == audited["goal_sha256"],
            "different source, goal or packet")
    print("ACCEPTED and AUDITED", len(audited["checked"]), "steps")

    # Lose bit 2 of the second parity word in both the claim and the independent data.
    weaker = folder / "dropped.json"
    weaker.write_text(json.dumps(goal(3), indent=2) + "\n")
    missing = folder / "dropped.ent"
    before, second = original.split(b"branch inverted")
    missing.write_bytes(before + b"branch inverted" + second.replace(b"  equation 00100000001 = 1;\n", b""))
    refused = propose(missing, weaker, 2)
    conflicts = [msg for msg in refused["notes"] if "Feasible input" in msg]
    require(not refused["proposals"] and len(conflicts) == 1 and "yields 100" in conflicts[0], refused)
    print(conflicts[0])
    refused = invoke(reader, 1, "audit", packet, "--source", changed, "--expect", weaker)
    require(refused["status"] == "REJECTED" and
            refused["reason"] == "bundled goal differs from the independent goal", refused)
    print("No proposal for the weaker capture. The original packet cannot cross goals.")


if __name__ == "__main__":
    main()
