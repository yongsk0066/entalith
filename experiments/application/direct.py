"""Compile a reviewed direct Lean study and check Study.result at a separate goal.

Lean source is executable. Only use this test driver after inspecting the source.
Neither the product nor its data-only audit imports these modules.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from goals import OBSERVATION, Goal, canonical
from replay import POLICY, Review, Workspace, digest, installation


def stage(ws):
    modules = ws.sources_for("language.Elaborate", "audit.Replay", "library.binary.View")
    ws.compile(modules, main=None)
    reference = ROOT / "experiments/authoring/Compare.lean"
    (ws.work / "Compare.lean").write_bytes(reference.read_bytes())


def compare(ws, source: bytes, goal: Goal):
    def lean(*args):
        cmd = [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", *args]
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, cwd=ws.work, env=ws.env,
                              capture_output=True, timeout=180, check=True).stdout

    if goal.description.get("format") != OBSERVATION:
        raise ValueError("the trial uses an observation goal")
    target = goal.request(ws.review, "", None, check=False)
    (ws.work / "expected.json").write_bytes(canonical(target))
    (ws.work / "Study.lean").write_bytes(source)
    (ws.work / "Study.olean").unlink(missing_ok=True)
    lean("-o", "Study.olean", "Study.lean")
    report = json.loads(lean("--run", "Compare.lean", "expected.json"))
    if report["code"] != 0 or not report["checked"]:
        raise ValueError(f"direct proof refused: {report.get('reason')}")
    return dict(report, policy=POLICY, review_sha256=ws.review.identity,
                source_sha256=digest(source), goal_sha256=goal.identity, lean=ws.commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="reviewed Lean file defining Study.result")
    parser.add_argument("--expect", required=True, type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    review = Review.load()
    source, goal = args.source.read_bytes(), Goal.from_file(args.expect.read_bytes())
    with TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        stage(ws)
        try:
            report = compare(ws, source, goal)
        except subprocess.CalledProcessError as exc:
            sys.stderr.buffer.write(exc.stdout + exc.stderr)
            return 1
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print(f"REPLAYED Study.result at {report['goal_sha256']}")
        print(f"{report['policy']}  {', '.join(report['axioms'])}")
        print(f"review {report['review_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
