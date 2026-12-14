"""Compare fixed direct proofs and contracts at the same independently supplied type."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
from controls import change_controls, expanded, heterogeneous_controls, union_controls
from evidence import Packet, Submission, pack, run
from fixtures import edits, trials
from observation_oracle import outcomes
from replay import Review, ReviewError, Workspace, call

LEAN_FAILURES = {
    "reader/paused": "Right → GlobalBytes",
    "reader/stale": "RightLater",
    "recovery/change": "maps epoch 2 0 east",
    "recovery/old-evidence": "accepts west",
    "recovery/witness-101": "accepts west",
    "telemetry/old-evidence": "accepts boardA",
}


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def run_lean(ws, args, failure=None):
    result = subprocess.run([ws.lean, "-DwarningAsError=true", "-DautoImplicit=false", *args],
                            cwd=ws.work, env=ws.env, check=False, timeout=180,
                            stdin=subprocess.DEVNULL, capture_output=True)
    output = (result.stdout + result.stderr).decode()
    if failure:
        require(result.returncode == 1 and failure in output and "type mismatch" in output.lower(),
                f"expected {failure!r}, received {output[-1200:]}")
        return None
    require(result.returncode == 0, output[-1200:])
    return result.stdout


def direct(ws, trial):
    (ws.work / "Study.lean").write_text(trial.direct)
    (ws.work / "Study.olean").unlink(missing_ok=True)
    failed = LEAN_FAILURES.get(trial.name)
    run_lean(ws, ["-o", "Study.olean", "Study.lean"], failed)
    if failed:
        return None
    data = trial.target.request(ws.review, "", None, check=False)
    (ws.work / "expected.json").write_text(json.dumps(data))
    negative = "declaration type mismatch" if trial.expected == "mismatch" else None
    out = run_lean(ws, ["--run", "Compare.lean", "expected.json"], negative)
    if negative:
        return None
    proof = json.loads(out)
    require(proof["code"] == 0, f"{trial.name} failed independent replay")
    return proof


def compare(ws, trial, replay, parent):
    code = {"accept": 0, "open": 2}.get(trial.expected, 1)
    require(replay["code"] == code, f"{trial.name}: {replay.get('reason', 'unexpected success')}")
    require(replay["approved"] == (code == 0), trial.name)
    truth = None
    if trial.target.expected:
        g = trial.target.description
        actual = outcomes(g)
        truth = set(actual) == {g["answer"]}
        require(truth == (trial.expected != "false"), trial.name)
    proof = direct(ws, trial)
    require((proof is not None) == replay["approved"], f"disagreement at {trial.name}")
    if proof:
        for key in ("statement", "axioms"):
            require(proof[key] == replay[key], f"{key} mismatch at {trial.name}")
        require(proof["checked"] == [replay["goal"]], trial.name)
    return {
        "case": trial.name,
        "parent": trial.parent,
        "goal_sha256": trial.target.identity,
        "oracle": truth,
        "contract": replay["status"],
        "diagnostic": replay.get("reason"),
        "prefix": len(replay.get("checked", [])),
        "direct": "verified" if proof else "type mismatch",
        "axioms": proof["axioms"] if proof else None,
        "statement": len(proof["statement"]) if proof else None,
        "closures": [len(proof["dependencies"]), len(replay["dependencies"])] if proof else None,
        "lean": edits(parent.direct if parent else "", trial.direct, True),
        "ent": edits(parent.source if parent else "", trial.source, False),
    }


def measure(review, prefix, work):
    series = list(trials(review))
    indexed = {t.name: t for t in series}
    require(len(series) == len(indexed), "duplicate edit")
    applications = [Submission(t.target, t.source) for t in series]
    ws = Workspace(review, work, installed=prefix)
    reports = run(ws, applications)
    baseline = dict(zip(indexed, reports, strict=True))
    families = expanded(ws, indexed, baseline)
    heterogeneous = heterogeneous_controls(ws)
    unions = union_controls(ws)
    records = []
    (work / "Compare.lean").write_bytes((HERE / "Compare.lean").read_bytes())
    for t, report in zip(series, reports, strict=True):
        row = compare(ws, t, report, indexed.get(t.parent))
        print(f"{t.name:25} {row['contract']:10} {row['direct']:14} "
              f"proof edits {row['lean']['proof']} / {row['ent']['proof']}", flush=True)
        records.append(row)
    # Try old receipts at new goals. A successful re-proof can coexist
    # with mandatory rejection of the previous receipt.
    receipts = {t.name: pack(a, r) for t, a, r in zip(series, applications, reports, strict=True)
                if r["approved"]}
    stale = []
    for t in series:
        if t.parent not in receipts or t.target.identity == indexed[t.parent].target.identity:
            continue
        try:
            Packet.read(review, t.target, receipts[t.parent])
        except ReviewError as exc:
            require("independent goal" in str(exc), str(exc))
            stale.append(t.name)
        else:
            raise AssertionError(f"{t.name} accepted a previous goal")
    revisions = change_controls(review, prefix, indexed, baseline)
    return {"trials": records, "old_receipts_rejected": stale,
            "branch_expansion": families, "heterogeneous": heterogeneous,
            "unions": unions, "review_changes": revisions}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="save measurements instead of checking the published file")
    args = p.parse_args()
    review = Review.load()
    prefix = Path(call(["lean", "--print-prefix"], ROOT).decode().strip())
    with tempfile.TemporaryDirectory(prefix="authoring-") as tmp:
        data = measure(review, prefix, Path(tmp))
    if args.output:
        args.output.write_text(json.dumps(data, indent=2) + "\n")
    else:
        require(data == json.loads((HERE / "results.json").read_text()), "published data changed")
    print(f"Two-branch enumeration {data['unions']}")
    extra = data["heterogeneous"]
    print(f"{extra['models']} generated models, {extra['verified']} verified, {extra['refused']} refused")
    print(f"{len(data['trials'])} paired edits, {len(data['old_receipts_rejected'])} stale receipts refused")


if __name__ == "__main__":
    main()
