"""Only for trusted Lean trial files inspected before execution."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from goals import Goal, OBSERVATION, canonical
from replay import POLICY, Review, Workspace, digest, installation


def stage(ws):
    modules = ws.sources_for("language.ObservationGoal", "language.Terms",
                             "audit.Replay", "library.binary.View")
    ws.compile(modules, main=None)
    (ws.work / "Direct.lean").write_bytes((HERE / "Direct.lean").read_bytes())


def compare(ws, source, raw):
    def lean(*args):
        cmd = [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", *args]
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, cwd=ws.work, env=ws.env,
                              capture_output=True, timeout=180, check=True).stdout

    goal = Goal.from_file(raw)
    if goal.description.get("format") != OBSERVATION:
        raise ValueError("expected an observation question")
    (ws.work / "question.json").write_bytes(raw)
    (ws.work / "Study.lean").write_bytes(source)
    (ws.work / "Study.olean").unlink(missing_ok=True)
    lean("-o", "Study.olean", "Study.lean")
    report = json.loads(lean("--run", "Direct.lean", "question.json"))
    if report.pop("question").encode() != canonical(goal.description):
        raise ValueError("question mismatch")
    return dict(report, policy=POLICY, review_sha256=ws.review.identity,
                source_sha256=digest(source), goal_sha256=goal.identity, lean=ws.commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expect", required=True, type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    review = Review.load()
    with TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        stage(ws)
        try:
            report = compare(ws, args.source.read_bytes(), args.expect.read_bytes())
        except subprocess.CalledProcessError as exc:
            sys.stderr.buffer.write(exc.stdout + exc.stderr)
            return 3
    if args.json:
        print(json.dumps(report, sort_keys=True))
    if report["code"] or not report["checked"]:
        print(f"REFUSED {report.get('reason')}", file=sys.stderr)
        return 1
    if not args.json:
        print(f"REPLAYED Study.result at {report['goal_sha256']}")
        print(f"{report['policy']}  {', '.join(report['axioms'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
