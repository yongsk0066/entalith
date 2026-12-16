"""Check both the original binary goals and the minimum shared archive layout."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from replay import Review, Workspace, call, installation, module_file

DRIVER = "experiments.application.LiteralMain"


def cases():
    for task, producer, consumer in (("base", "Original", "Bank"), ("one", "Reverse", "BitOrder"),
                                     ("two", "Fold", "CaseLoss")):
        data = ROOT / "contracts/literals"
        yield dict(data=(data / f"{producer}.ent").read_text("ascii"),
                   plan=(data / f"{consumer}.ent").read_text("ascii"),
                   question=(ROOT / "goals/literals" / f"{consumer}.json").read_text("ascii"),
                   original=(HERE / task / "goal.json").read_text("ascii"))


def link(ws):
    sources = ws.sources_for("language.Terms", "language.ObservationGoal", "language.Codebook")
    for name in ("callers.Audit", "application.Reading", "application.Translation",
                 "application.Literal", "application.Archive", "application.LiteralMain"):
        module = "experiments." + name
        sources[module] = (ROOT / module_file(module)).read_bytes()
    ws.compile(sources, main=DRIVER)
    path = ws.work / "literal.json"
    path.write_text(json.dumps(list(cases())))
    cmd = [ws.lean, "-DwarningAsError=true", "-DautoImplicit=false", "--run", module_file(DRIVER), path]
    return json.loads(call(cmd, ws.work, ws.env, timeout=420))


if __name__ == "__main__":
    review = Review.load()
    with tempfile.TemporaryDirectory() as tmp:
        report = link(Workspace(review, Path(tmp), installed=installation(None, review)))
    print("Kernel checked", report["tables"], "tables with", report["dependencies"],
          "declarations and axioms", report["axioms"])
    layout = report["archive"]
    print("Kernel checked the 17-bit minimum, fold and hidden-writer conflicts with",
          layout["dependencies"], "declarations and axioms", layout["axioms"])
