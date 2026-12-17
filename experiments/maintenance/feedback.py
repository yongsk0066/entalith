"""Time five scripted maintenance routes through the same terminal judgment."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editors
from meter import Meter, require, series
from repairs import APP, CASES, ROOT, digest

ARMS = ("lean", "lean-editor", "ent", "ent-editor", "ent-generate")


def exercise(setup, app, edit, arm, work):
    """Only the published 0.8 examples. Active pilot files never enter this routine."""
    require((app, edit) in CASES and arm in ARMS, "unregistered task")
    lean = arm.startswith("lean")
    loss = edit == "loss"
    route, name = ("lean", "Study.lean") if lean else ("ent", "proof.ent")
    prior = APP / f"submissions/{app}-{route}-base" / name
    prior_goal = APP / app / "base/goal.json"
    goal = APP / app / ("two" if loss else "one") / "goal.json"
    current = None if loss else APP / f"submissions/{app}-{route}-one" / name
    feedback = {}
    if arm == "lean-editor":
        feedback, source = editors.lean(work, setup, prior, current, prior_goal, goal)
    elif arm in ("ent-editor", "ent-generate"):
        model = ROOT / f"contracts/changes/{app}-{edit}.ent"
        feedback, source = editors.entalith(work, setup, prior, model, current, prior_goal, goal,
                                           arm == "ent-generate")
    else:
        source = current
    if source is None:
        # Identical published pair for every non-generating arm.
        source = APP / f"submissions/{app}-ent-two/pair.json"
    return prior, goal, source, feedback


def run(setup, r, app, edit, arm):
    lean = arm.startswith("lean")
    loss = edit == "loss"
    review = digest(ROOT / "review/inputs.toml")
    require(json.loads((setup / "setup.json").read_bytes())["review"] == review, "different review")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        work = folder / "author"
        work.mkdir()
        timer = Meter()
        prior, goal, source, feedback = exercise(setup, app, edit, arm, work)
        sent = folder / "submission"
        shutil.copyfile(source, sent)
        timer.mark("editing", feedback=feedback)
        direct = HERE / "direct.py"
        cli = ROOT / "bin/entalith"
        # Use explicit independent rechecks even when an editor has diagnosed a problem.
        stale = [direct, prior] if lean else [cli, "verify", prior]
        failure = timer.run("stale", [*stale, "--expect", goal, "--json"], code=1)
        require(failure["code"] == 1 and not failure.get("approved")
                and ("type mismatch" in failure["reason"] if lean else
                     ("epoch" if app == "join" else "equation") in failure["reason"]),
                "wrong stale control")
        packet = folder / "candidate.vproof"
        pair = APP / "pair.py"
        if loss:
            first = timer.run("issue", [pair, sent, "--expect", goal], raw=True)
            require(first.startswith(b"CONFLICT "), first)
        else:
            cmd = [direct, sent] if lean else [cli, "verify", sent, "--bundle", packet]
            first = timer.run("issue", [*cmd, "--expect", goal, "--json"])
            require(first["code"] == 0 and (first["checked"] if lean else first["approved"]), "issuer")
        receiver = folder / "recipient"
        receiver.mkdir()
        incoming, question = receiver / "source", receiver / "question.json"
        shutil.copyfile(sent, incoming)
        shutil.copyfile(goal, question)
        bundle = receiver / "received.vproof"
        if packet.exists():
            shutil.copyfile(packet, bundle)
        timer.mark("transfer", source=incoming.stat().st_size, packet=bundle.stat().st_size if bundle.exists() else 0)
        if loss:
            second = timer.run("recipient", [pair, incoming, "--expect", question], raw=True, cwd=receiver)
            require(first == second, "different reading")
            words = second.decode().split()
            require(len(words) == 6 and words[2] == "and" and words[4] == "at", second)
            outcome = dict(readings=sorted(words[1:4:2]), checked=words[-1])
        else:
            cmd = [direct, incoming] if lean else [cli, "audit", bundle, "--source", incoming]
            second = timer.run("recipient", [*cmd, "--expect", question, "--json"], cwd=receiver)
            require(second["code"] == 0 and (second["checked"] if lean else
                    second["approved"] and second["status"] == "AUDITED"), "recipient")
            for key in ("source_sha256", "goal_sha256", "statement", "axioms", "policy", "review_sha256"):
                require(first[key] == second[key], key)
            require(second["review_sha256"] == review and second["policy"] == "strict-constructive"
                    and set(second["axioms"]) <= {"propext", "Quot.sound"}, "policy")
            outcome = dict(statement=sha256(json.dumps(second["statement"], sort_keys=True).encode()).hexdigest(),
                           axioms=second["axioms"], checked=second["goal_sha256"])
        return timer.finish(task=[r, app, edit, arm], review=review, outcome=outcome, goal=digest(goal),
                            stale=failure["reason"], source=digest(incoming),
                            packet=digest(bundle) if bundle.exists() else None)


def order():
    result = []
    for i in range(5):
        for j in range(len(CASES)):
            app, edit = CASES[(j - i) % len(CASES)]
            k = (i + CASES.index((app, edit))) % len(ARMS)
            for arm in ARMS[k:] + ARMS[:k]:
                result.append((str(i + 1), app, edit, arm))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("setup", type=Path, help="directory for the two installations")
    p.add_argument("--previous", type=Path, help="also prepare the 0.8 generator from this checkout")
    p.add_argument("--out", type=Path, help="new recording, omit to prepare the installations")
    p.add_argument("--worker", nargs=4, help=argparse.SUPPRESS)
    args = p.parse_args()
    setup = args.setup.resolve()
    if args.out is None:
        editors.prepare(setup, args.previous.resolve() if args.previous else None)
    elif args.previous:
        p.error("pass --previous only when preparing the installations")
    else:
        series(__file__, args, order(), lambda *task: run(setup, *task),
               [setup, "--out", args.out])
