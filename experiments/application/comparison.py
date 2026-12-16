"""Replay the fixed, reviewed study sources against independent questions.

The direct arm compiles Lean. Never pass an unreviewed submission to this experiment.
Use bin/entalith audit for ordinary untrusted proof data.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(HERE)]
import direct
from evidence import Packet, Submission, pack, run
from goals import Goal, decode
from observation_oracle import worlds
from pair import compare
from replay import Review, ReviewError, Workspace, digest, installation

BASELINE = "76d4b9ea9ade9154ed36d14ae4ea0305545da815b5cd2a75cf14d3781525c6fd"
SOURCES = HERE / "submissions"


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def goal(app, task):
    return Goal.from_file((HERE / app / task / "goal.json").read_bytes())


def answer(app, route, task):
    name = "pair.json" if task == "two" else ("proof.ent" if route == "ent" else "Study.lean")
    return (SOURCES / f"{app}-{route}-{task}" / name).read_bytes()


def enumerate_goal(expected):
    branches = expected.description["branches"]
    require(all(b["inputs"] <= 16 for b in branches), "unexpected study domain")
    return {(b["id"], word): out for b in branches for word, _, out in worlds(b)}


def check_stale(ws, app, expected, original):
    old = Submission(expected, answer(app, "ent", "base").decode())
    stale, = run(ws, [old])
    require(stale["code"] == 1 and not stale["approved"], "base source accepted")
    try:
        Packet.read(ws.review, expected, original)
    except ReviewError as exc:
        require("independent goal" in str(exc), str(exc))
    else:
        raise AssertionError("stale packet accepted")
    try:
        direct.compare(ws, answer(app, "lean", "base"), expected)
    except subprocess.CalledProcessError as exc:
        require(exc.returncode == 1 and b"declaration type mismatch" in exc.stdout + exc.stderr,
                "unexpected direct failure")
    else:
        raise AssertionError("stale theorem accepted")
    return dict(source=stale["status"], packet="different goal", direct="type mismatch")


def check_pair(app, target, truth):
    require(len(set(truth.values())) > 1, "no disagreement")
    decisions = {}
    for route in ("lean", "ent"):
        witness = decode(answer(app, route, "two"))
        labels = compare(target, witness)
        for label, side in zip(labels, ("left", "right"), strict=True):
            value = witness[side]
            require(truth[(value["id"], value["bits"])] == label, "witness mismatch")
        decisions[route] = labels
    return decisions


def check_positive(ws, app, task, target, truth):
    require(set(truth.values()) == {target.description["answer"]}, "wrong or empty decision")
    plain = direct.compare(ws, answer(app, "lean", task), target)
    item = Submission(target, answer(app, "ent", task).decode("ascii"))
    result, = run(ws, [item])
    require(result["approved"] and plain["checked"] == [result["goal"]], (app, task))
    for key in ("review_sha256", "goal_sha256", "lean", "policy", "statement", "axioms"):
        require(result[key] == plain[key], f"{app} {task} differs at {key}")
    require(set(result["axioms"]) <= {"propext", "Quot.sound"}, "policy")
    bundle = pack(item, result)
    facts = dict(axioms=result["axioms"], packet=digest(bundle), statement=result["statement"],
                 steps=len(result["checked"]), subject=result["goal"],
                 closures=dict(ent=len(result["dependencies"]), lean=len(plain["dependencies"])),
                 sources=dict(ent=result["source_sha256"], lean=plain["source_sha256"]))
    return facts, bundle


def exercise(ws, packets):
    direct.stage(ws)
    cases = {}
    for app in ("join", "registry"):
        for task in ("base", "one", "two"):
            target = goal(app, task)
            truth = enumerate_goal(target)
            key = f"{app}-{task}"
            record = dict(goal=target.identity, readings=Counter(truth.values()))
            if task != "base":
                record["stale"] = check_stale(ws, app, target, packets[f"{app}-base"])
            if task == "two":
                record["conflict"] = check_pair(app, target, truth)
            else:
                record["proof"], packets[key] = check_positive(ws, app, task, target, truth)
            cases[key] = record
    return dict(review=ws.review.identity, lean=ws.commit, cases=cases)


def audit(ws, packets):
    loaded = []
    for tag, data in packets.items():
        app, task = tag.split("-")
        source = answer(app, "ent", task).decode()
        loaded.append(Packet.read(ws.review, goal(app, task), data, source=source))
    fresh = run(ws, [p.item for p in loaded])
    for packet, result in zip(loaded, fresh, strict=True):
        require(packet.compare(result)["status"] == "AUDITED", result.get("reason"))


def check_comparison(results, baseline, effort):
    """A new review can change the packet. Everything the two routes proved must survive."""
    require(baseline["review"] == BASELINE and results["lean"] == baseline["lean"], "baseline")
    require(results["cases"].keys() == baseline["cases"].keys(), "different questions")
    for key, case in results["cases"].items():
        app, task = key.split("-")
        prior = baseline["cases"][key]
        proved = "proof" in case
        if proved:
            proof = prior["proof"]
            trial = effort["rounds"][f"{app}-ent-{task}"]
            require(proof["packet"] == trial["packet"], key + " differs from the trial")
            same = proof["packet"] == case["proof"]["packet"]
            require(same == (results["review"] == BASELINE), key + " packet identity")
            prior = dict(prior, proof=dict(proof, packet=case["proof"]["packet"]))
        require(case == prior, key + " proof, refusal or scope changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="record a new run in a fresh file")
    parser.add_argument("--emit", type=Path, help="write the data packets after independent audit")
    args = parser.parse_args()
    review = Review.load()
    toolchain = installation(None, review)
    packets = {}
    with tempfile.TemporaryDirectory() as tmp:
        results = exercise(Workspace(review, Path(tmp), installed=toolchain), packets)
    with tempfile.TemporaryDirectory() as tmp:
        audit(Workspace(review, Path(tmp), installed=toolchain), packets)
    name = "baseline" if review.identity == BASELINE else "comparison"
    text = json.dumps(results, indent=2, sort_keys=True) + "\n"
    if not args.out:
        check_comparison(json.loads(text), json.loads((HERE / "baseline.json").read_bytes()),
                         json.loads((HERE / "effort.json").read_bytes()))
    if args.out:
        with args.out.open("x") as file:
            file.write(text)
    else:
        require(text == (HERE / f"{name}.json").read_text(), f"{name} changed")
    if args.emit:
        args.emit.mkdir()
        for tag, data in packets.items():
            with (args.emit / (tag + ".vproof")).open("xb") as file:
                file.write(data)
    print(name, "four matched proofs, four audits, four stale triples and four counterexamples")


if __name__ == "__main__":
    main()
