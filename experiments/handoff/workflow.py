"""Repeat the machine checks from the independent author and reader walkthrough."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from controls import APP, ROOT, digest, require, solution
from goals import canonical

CLI = ROOT / "bin/entalith"
CASES = ("join-one", "join-two", "registry-one", "registry-two")
CHECKS = {"join": (2, 6, 2), "registry": (0, 4, 5)}
ISSUER = ("source_sha256", "goal_sha256", "inputs_sha256", "review_sha256", "lean", "policy")


def receipt(row):
    keep = {*ISSUER, "status", "code", "approved", "mode", "reason", "bundle_sha256",
            "previous_question", "current_question", "pair", "checks"}
    return dict(response=digest(canonical(row)), **{k: v for k, v in row.items() if k in keep})


def invoke(code, *args):
    run = subprocess.run([*args, "--json"], capture_output=True, timeout=300)
    row = json.loads(run.stdout)
    require(run.returncode == row["code"] == code, (run.returncode, row.get("reason")))
    diagnostic = args[0].name == "entalith-explain"
    require(row["approved"] is (code == 0 and not diagnostic), "unexpected approval")
    if diagnostic:
        require(row["previous"]["status"] == "ACCEPTED" and row["conflict"]["status"] == "AUDITED",
                "explanation without replay")
    return receipt(row)


def inputs(name, home):
    domain, edit = name.split("-")
    old = solution(domain, "ent", "base")
    base = APP / domain / "base/goal.json"
    current = APP / domain / edit / "goal.json"
    source = home / (name + (".ent" if edit == "one" else ".json"))
    packet = home / (name + ".vproof")
    return old, base, current, source, packet


def repeat(prepared, folder):
    result = {}
    for name in CASES:
        old, base, current, source, packet = inputs(name, folder)
        stale = invoke(1, CLI, "verify", old, "--expect", current)
        ent, pair = folder / (name + ".ent"), folder / (name + ".json")
        review = subprocess.run([ROOT / "bin/entalith-repair", old, "--prepared", prepared, "--refresh",
                                 "--previous-expect", base, "--expect", current, "--review",
                                 "--out", ent, "--counterexample", pair],
                                capture_output=True, input=b"1\n", timeout=120)
        require(review.returncode == 0 and source.exists() and ent.exists() != pair.exists(),
                (name, review.stdout[-250:], review.stderr[-250:]))
        claim = ["--claim", "conflict"] if pair.exists() else []
        issue = invoke(0, CLI, "verify", source, "--expect", current, *claim, "--bundle", packet)
        require(issue["bundle_sha256"] == digest(packet.read_bytes())
                and issue["source_sha256"] == digest(source.read_bytes()), name)
        result[name] = dict(old=stale, issue=issue)
        print(name, "issued", flush=True)

    for name in CASES:
        domain, edit = name.split("-")
        old, base, current, source, packet = inputs(name, folder)
        other = inputs(("registry" if domain == "join" else "join") + "-" + edit, folder)[3]
        conflict = ["--claim", "conflict"]
        claim = conflict if edit == "two" else []
        row = result[name]
        for key, chosen, text, mode in (("audit", current, source, claim),
                                        ("wrong-goal", base, source, claim),
                                        ("wrong-source", current, other, claim),
                                        ("wrong-claim", current, source, [] if claim else conflict)):
            row[key] = invoke(0 if key == "audit" else 1, CLI, "audit", packet,
                              "--source", text, "--expect", chosen, *mode)
        if edit == "two":
            bit, cause, control = CHECKS[domain]
            for n, (kind, index) in enumerate((("cause", cause), ("misattributed", control))):
                row[kind] = invoke(n, ROOT / "bin/entalith-explain", packet, "--previous", old,
                                   "--previous-expect", base, "--expect", current,
                                   "--check", str(bit), str(index), "cause")
            require(row["cause"]["pair"] == row["misattributed"]["pair"], "pair changed")
        print(name, "received", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        received = repeat(args.prepared.resolve(), Path(tmp))
        reference = json.loads((HERE / "workflow.json").read_bytes())
        for name, entries in received.items():
            for key, entry in entries.items():
                require(canonical(entry) == canonical(reference[name][key]), (name, key, entry))
        require(canonical(received) == canonical(reference), "incomplete walkthrough")
    print("Four old-evidence refusals, four issues, four audits, twelve crossed refusals and four diagnoses")
