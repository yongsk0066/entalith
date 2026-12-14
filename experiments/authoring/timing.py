"""Measure fresh and same-workspace audit on one fixed bundle."""
from pathlib import Path
import json
from statistics import median
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from evidence import Packet, Submission, pack, run
from goals import Goal
from replay import Review, Workspace, call, digest, read_plan


def measure():
    review = Review.load()
    prefix = Path(call(["lean", "--print-prefix"], ROOT).decode().strip())
    goal = Goal.select(review, str(ROOT / "goals/recovery.json"))
    item = Submission(goal, read_plan(ROOT / "contracts/recovery.ent"))
    with tempfile.TemporaryDirectory(prefix="issue-") as tmp:
        result, = run(Workspace(review, Path(tmp), installed=prefix), [item])
    receipt = pack(item, result)
    samples = {"fresh": [], "same_workspace": []}
    for _ in range(5):
        with tempfile.TemporaryDirectory(prefix="audit-") as tmp:
            ws = Workspace(review, Path(tmp), installed=prefix)
            for key in samples:
                start = perf_counter()
                packet = Packet.read(review, goal, receipt, source=item.source)
                fresh, = run(ws, [packet.item])
                packet.compare(fresh)
                samples[key].append(round(perf_counter() - start, 3))
    return {"review": review.identity, "bundle": digest(receipt), "bytes": len(receipt),
            "seconds": samples, "medians": {k: median(v) for k, v in samples.items()}}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
