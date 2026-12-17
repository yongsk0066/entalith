"""Replay reviewed historical submissions. Inspect all Lean sources before use."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT / "experiments/application")]
import direct
from design import read, verify
from evidence import Packet, Submission, pack, run
from goals import CHANGE, Goal, canonical, decode
from meter import require
from pair import compare
import pilot
from replay import Review, ReviewError, Workspace, digest, installation


@contextmanager
def workspace(review):
    with tempfile.TemporaryDirectory() as temp:
        yield Workspace(review, Path(temp), installed=installation(None, review))


def negative(target, raw):
    """Reconstruct the submitted pair itself, without a search for an easier pair."""
    pair = decode(raw)
    labels = compare(target, pair)
    samples = [dict(branch=pair[side]["id"], input=pair[side]["bits"], reading=value)
               for side, value in zip(("left", "right"), labels, strict=True)]
    data = dict(format="entalith.obstruction/1", kind="conflict", samples=samples,
                goal_sha256=target.identity)
    return Submission(target.assess("conflict"), canonical(data).decode("ascii"))


def reject_stale(ws, source, goal):
    if source.suffix == ".lean":
        try:
            report = direct.compare(ws, source.read_bytes(), goal.raw)
        except subprocess.CalledProcessError as exc:
            require(b"declaration type mismatch" in exc.stdout + exc.stderr, "unrelated Lean failure")
        else:
            require(report["code"] == 1 and "type mismatch" in report["reason"], "stale theorem")
    else:
        report, = run(ws, [Submission(goal, source.read_text("ascii"))])
        require(report["code"] == 1 and not report["approved"] and "epoch" in report["reason"],
                "unexpected binding")


def check_endpoints(row, report, review):
    """Compare the recorded proof decisions at both ends with fresh replay."""
    for role in pilot.ROLES:
        results = [c for c in row[role]["attempts"]
                   if c["mode"] == "proof" and c["code"] == 0 and c["source"] == row["source"]]
        require(results and all(c["checked"] == report["goal_sha256"] for c in results), role)
        if review == report["review_sha256"]:
            require(all(c["declarations"] == len(report["dependencies"])
                        and c["axioms"] == report["axioms"] for c in results), "trial kernel closure")


def exercise(ws, trial, baseline):
    direct.stage(ws)
    negatives, positives = [], []
    subjects = {}
    counts = Counter()
    for row in trial["trials"]:
        if not row["correct"]:
            counts["incomplete"] += 1
            continue
        label, arm, step = (row[k] for k in ("label", "arm", "step"))
        kind = baseline[label][step]["decision"]
        path = pilot.source(label, arm, step, kind)
        raw = path.read_bytes()
        require(row["source"] == digest(raw), path)
        goal = Goal.from_file((HERE / label / step / "goal.json").read_bytes())
        if step != "base":
            reject_stale(ws, pilot.source(label, arm, "base", "unique"), goal)
            counts["stale"] += 1
        if kind == "conflict":
            negatives.append((row, negative(goal, raw)))
        elif path.suffix == ".lean":
            result = direct.compare(ws, raw, goal.raw)
            require(result["code"] == 0 and len(result["checked"]) == 1, path)
            check_endpoints(row, result, trial["review"])
            subjects.setdefault((label, step), []).append(result)
            counts["lean"] += 1
        else:
            positives.append((row, Submission(goal, raw.decode("ascii"))))
    # A batch groups requests, but never takes a participant's verdict as input.
    packets = []
    for name, items in (("agreement", positives), ("conflict", negatives)):
        for i in range(0, len(items), 8):
            batch = items[i:i+8]
            results = run(ws, [item for _, item in batch])
            for (row, item), report in zip(batch, results, strict=True):
                require(report["approved"] and report["code"] == 0, report.get("reason"))
                data = pack(item, report)
                if name == "agreement":
                    check_endpoints(row, report, trial["review"])
                    if trial["review"] == ws.review.identity:
                        require(digest(data) == row["packet"], "different packet")
                    subjects.setdefault((row["label"], row["step"]), []).append(report)
                counts[name] += 1
                packets.append((item, data))
    for key, reports in subjects.items():
        names = ("review_sha256", "goal_sha256", "lean", "statement", "policy")
        require(all(all(r[k] == reports[0][k] for k in names) for r in reports), key)
        for r in reports:
            require(set(r["axioms"]) <= {"propext", "Quot.sound"}, key)
        # The statement field lists declaration names. Different questions can
        # use the same names. Retain the separate goal identity in the trace.
        print(*key, len(reports), "replays", "goal", reports[0]["goal_sha256"],
              "statement names", digest(canonical(reports[0]["statement"])),
              "axioms", [r["axioms"] for r in reports])
    return counts, packets


def audit(ws, packets):
    by_kind = {False: [], True: []}
    for item, data in packets:
        incoming = Packet.read(ws.review, item.goal, data, source=item.source)
        changed = item.goal.description["format"] == CHANGE
        if changed:
            positive, _ = item.goal.questions
            try:
                Packet.read(ws.review, positive, data)
            except ReviewError as exc:
                require("goal" in str(exc), exc)
            else:
                raise AssertionError("negative evidence accepted as a unique reading")
        by_kind[changed].append(incoming)
    for group in by_kind.values():
        for i in range(0, len(group), 8):
            batch = group[i:i+8]
            for packet, actual in zip(batch, run(ws, [p.item for p in batch]), strict=True):
                require(packet.compare(actual)["status"] == "AUDITED", "independent audit")


def main():
    questions = verify()
    trial, baseline = read("trials.json"), read("oracle.json")
    pilot.review(trial, baseline, questions)
    review = Review.load()
    with workspace(review) as ws:
        counts, packets = exercise(ws, trial, baseline)
    with workspace(review) as ws:
        audit(ws, packets)
    require(sum(counts[k] for k in ("incomplete", "lean", "agreement", "conflict")) == 48,
            "unaccounted trials")
    print("Trial review", trial["review"], "present", review.identity)
    print(json.dumps(counts, sort_keys=True), len(packets), "audited")


if __name__ == "__main__":
    main()
