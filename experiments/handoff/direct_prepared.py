"""Matched prepared control for four inspected Lean sources. Never run submitted Lean here."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT), str(HERE.parent / "maintenance")]
from direct import compare
from preparation.store import Context, Installation, product, require
from replay import Review, Workspace, digest, installation

STUDIES = HERE.parent / "application/submissions"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expect", type=Path, required=True)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--review", required=True)
    args = parser.parse_args()
    start = monotonic_ns()
    review = Review.load()
    require(review.identity == args.review, "different review")
    source, question = args.source.read_bytes(), args.expect.read_bytes()
    allowed = [(STUDIES / f"{domain}-lean-{step}/Study.lean").read_bytes()
               for domain in ("join", "registry") for step in ("base", "one")]
    require(source in allowed, "only the four trusted studies can run")
    script = (HERE.parent / "maintenance/Direct.lean").read_bytes()
    require(digest(script) == "74fb2f30c0c93239d9ed81ab6d536fd06dcce0514e50c20921a4b384abb14dd5",
            "direct harness changed")
    read = monotonic_ns()
    ctx = Context.select(review, installation(None, review), ("observation",), None)
    ready = monotonic_ns()
    local = Installation.load(args.build, ctx, args.pin)
    loaded = monotonic_ns()
    with TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=ctx.prefix)
        modules = ws.sources_for("language.ObservationGoal", "language.Terms", "audit.Replay", "library.binary.View")
        for name in modules:
            path = ws.work / product(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(local.modules[name])
            path.chmod(0o400)
        (ws.work / "Direct.lean").write_bytes(script)
        report = compare(ws, source, question)
        require(all((ws.work / product(n)).read_bytes() == local.modules[n] for n in modules),
                "compiled import changed during replay")
    local.check()
    require(args.source.read_bytes() == source and args.expect.read_bytes() == question, "input changed")
    end = monotonic_ns()
    print(json.dumps(dict(acquire_ns=read-start, environment_ns=ready-read,
                          installation_ns=loaded-ready, replay_and_validation_ns=end-loaded,
                          total_ns=end-start, restored=len(modules)), sort_keys=True), file=sys.stderr)
    print(json.dumps(report, sort_keys=True))
    return 1 if report["code"] or not report["checked"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
