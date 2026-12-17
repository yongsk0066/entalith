"""Cost of maintaining the two published application guarantees through receipt."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "experiments/application"
sys.path.insert(0, str(HERE))
from meter import Meter, require, series
from versions import OLD

ARMS = ("rebuild", "witness", "translate", "fallback", "previous")
CASES = (("join", "repair"), ("registry", "loss"), ("registry", "repair"), ("join", "loss"))
MAP_ARMS = ("translate", "transport")
MAP_CASES = tuple(task for task in CASES if task[1] == "repair")


def order(*, maps=False):
    out = []
    if maps:
        for i in range(5):
            cases = MAP_CASES[::-1] if i % 2 else MAP_CASES
            for j, (app, edit) in enumerate(cases):
                arms = MAP_ARMS[::-1] if j else MAP_ARMS
                for arm in arms:
                    out.append((str(i + 1), app, edit, arm))
        return out
    for i in range(5):
        for j in range(len(CASES)):
            app, edit = CASES[(i + j) % len(CASES)]
            start = (i + CASES.index((app, edit))) % len(ARMS)
            for arm in ARMS[start:] + ARMS[:start]:
                out.append((str(i + 1), app, edit, arm))
    return out


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def evaluate(args, number, app, edit, arm):
    require((number, app, edit, arm) in order(maps=args.maps), "unknown workload")
    transport = arm == "transport"
    old, loss = arm == "previous", edit == "loss"
    root = args.previous if old else ROOT
    frontend = args.previous_prepared if old else args.prepared
    cli = root / "bin/entalith"
    review = digest(root / "review/inputs.toml")
    require(not old or review == OLD, "select v0.8.0")
    source = APP / f"submissions/{app}-ent-base/proof.ent"
    previous = APP / app / "base/goal.json"
    current = APP / app / ("two" if loss else "one") / "goal.json"
    spec = ROOT / "contracts/changes" / f"{app}-{edit}.ent"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        recipient = folder / "recipient"
        prior, original = folder / "base.ent", folder / "base.json"
        goal, model = folder / "current.json", folder / "change.ent"
        proof = folder / ("pair.json" if loss else "map.json" if transport else "result.ent")
        packet = folder / "result.vproof"
        timer = Meter()
        # Identical starting point. Reading and rejecting the old proof is
        # charged on every route, including explicit reconstruction.
        for path, out in [(source, prior), (previous, original), (current, goal), (spec, model)]:
            shutil.copyfile(path, out)
        base_bytes = prior.stat().st_size + original.stat().st_size
        timer.mark("inputs", retained=base_bytes, model=model.stat().st_size, goal=goal.stat().st_size)
        stale = timer.run("stale", [cli, "verify", prior, "--expect", goal, "--json"], code=1)
        require(not stale["approved"] and stale["status"] == "REJECTED"
                and stale["review_sha256"] == review, "expected a stale proof")
        command = [root / "bin/entalith-repair", model, "--expect", goal,
                   "--prepared", frontend, "--generate", "--json"]
        if arm == "fallback":
            # Real precondition failure. The prior source is associated with
            # the wrong independent question. Discard it and start over.
            bad = timer.run("discard", [*command, "--previous", prior,
                                         "--previous-expect", goal], code=3)
            require(not bad["approved"] and not bad["proposals"] and
                    "match both saved models" in bad["notes"][0], bad)
        if arm in ("witness", "translate", "transport"):
            command += ["--previous", prior, "--previous-expect", original,
                        "--retain", "witness" if arm == "witness" else "evidence"]
        if loss and not old:
            command += ["--counterexample", proof]
        if transport:
            command += ["--transport", proof]
        offer = timer.run("preview", command, code=2 if loss and old else 0)
        require(not offer["approved"] and offer["review_sha256"] == review, "proposal authority")
        carry = None
        if arm in ("witness", "translate", "transport"):
            branch, = offer["impact"]["branches"]
            saved = branch["carry"]
            carry = dict(action=branch["action"], witness=saved["retained_word"] is not None,
                         mixes=sum(row is not None for row in saved["transformed"]),
                         rows=len(saved["original"]), domain=branch["domain"])
        if transport:
            require(offer.get("written") == "preserve" and proof.is_file(), "missing substitution")
        elif not loss:
            choice, = offer["proposals"]
            selected = timer.run("select", [*command, "--choose", choice["id"], "--out", proof])
            require(not selected["approved"] and selected["selected"] == choice["id"]
                    and digest(proof) == choice["proposed_sha256"], "proposal changed")
        elif old:
            require(not offer["proposals"] and not proof.exists(), "unexpected loss proposal")
            # 0.8 cannot issue a negative theorem. Supply the already known
            # pair and time its two arithmetic checks as a separate endpoint.
            shutil.copyfile(APP / f"submissions/{app}-ent-two/pair.json", proof)
        else:
            require(offer["written"] == "conflict" and not offer["proposals"], "missing conflict")
        pair = loss and old
        claim = ["--claim", "conflict"] if loss else []
        if transport:
            claim = ["--claim", "preserve", "--previous-expect", original]
        if pair:
            pair_command = APP / "pair.py"
            first = timer.run("issue", [pair_command, proof, "--expect", goal], raw=True)
            require(first.startswith(b"CONFLICT "), "pair check")
        else:
            verified = timer.run("issue", [cli, "verify", proof, "--expect", goal, *claim,
                                           "--bundle", packet, "--json"])
            require(verified["approved"] and verified["review_sha256"] == review, "verification")
        recipient.mkdir()
        # Take the question again from the independent input. Only a
        # candidate source and (if issued) its bundle cross this boundary.
        question = recipient / "question.json"
        shutil.copyfile(current, question)
        if transport:
            # The recipient selects the earlier question independently too.
            prior_question = recipient / "original.json"
            shutil.copyfile(previous, prior_question)
            claim = ["--claim", "preserve", "--previous-expect", prior_question]
        incoming = recipient / proof.name
        shutil.copyfile(proof, incoming)
        handoff = recipient / packet.name
        if not pair:
            shutil.copyfile(packet, handoff)
        timer.mark("copy", proof=incoming.stat().st_size,
                   packet=0 if pair else handoff.stat().st_size)
        if pair:
            second = timer.run("recipient", [pair_command, incoming, "--expect", question], raw=True)
            require(first == second, "different pair reading")
        else:
            audited = timer.run("recipient", [cli, "audit", handoff, "--expect", question, *claim,
                                              "--source", incoming, "--json"], cwd=recipient)
            require(audited["status"] == "AUDITED" and audited["approved"]
                    and audited["review_sha256"] == review
                    and verified["goal_sha256"] == audited["goal_sha256"]
                    and verified["bundle_sha256"] == audited["bundle_sha256"] == digest(handoff),
                    "audit")
        comparison = {}
        if args.maps:
            target = audited["model"]["target"]
            if transport:
                require(target["kind"] == "preserve" and target["previous"], "prior question")
                target = target["current"]
            comparison = dict(conclusion=target, closure=len(audited["dependencies"]),
                              axioms=audited["axioms"], policy=audited["policy"])
        return timer.finish(task=[number, app, edit, arm], review=review, carry=carry, **comparison,
                            source=digest(incoming), goal=digest(question),
                            packet=None if pair else digest(handoff), stale=stale["reason"],
                            endpoint="pair" if pair else "conflict" if loss else "agreement")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--previous", type=Path)
    p.add_argument("--previous-prepared", type=Path)
    p.add_argument("--maps", action="store_true", help="separate comparison of factor and theorem transfer")
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--worker", nargs=4, help=argparse.SUPPRESS)
    args = p.parse_args()
    extra = [args.out, "--prepared", args.prepared]
    if args.maps:
        if args.previous or args.previous_prepared:
            p.error("--maps uses only the current tools")
        extra.append("--maps")
    elif not args.previous or not args.previous_prepared:
        p.error("the five-arm comparison needs --previous and --previous-prepared")
    else:
        extra.extend(["--previous", args.previous, "--previous-prepared", args.previous_prepared])
    series(__file__, args, order(maps=args.maps), lambda *task: evaluate(args, *task), extra)


if __name__ == "__main__":
    main()
