"""Inspect the new drivers in fresh workspaces, including a pinned external module."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entries import (ROOT, Project, Selection, Submission, arguments, census, evidence, link,
                     require, run)
from goals import CHANGE, Goal
from replay import Review, Workspace, installation


def changes():
    def read(domain, stage):
        return Goal.from_file((ROOT / f"experiments/application/{domain}/{stage}/goal.json").read_bytes())

    for domain in ("join", "registry"):
        for step, kind, name in (("one", "preserve", "map"), ("two", "conflict", "conflict")):
            before = read(domain, "base") if kind == "preserve" else None
            goal = read(domain, step).assess(kind, before)
            plan = (ROOT / f"contracts/changes/{domain}-{name}.json").read_text()
            yield evidence.Submission(goal, plan)


def inspect(ws, driver, profile, requests):
    ws.stage(driver, emit_c=True)
    # A selected library can be dynamically loaded without becoming a
    # native dependency of the driver. Inventory both closures separately.
    native = set(ws.built)
    ws.stage(profile.library)
    original = ws.invoke(driver, requests, ws.work)
    loaded, semantic = census(ws, driver, requests, original)
    require(loaded | {driver} == native and native | semantic == ws.built, "loaded imports differ")
    require(semantic == set(ws.review.resolve(profile.library, upstream=ws.reader())), "semantic imports differ")
    linked = link(ws, driver, requests, original, native=native)
    print(driver, "staged", len(ws.built), "imports", len(loaded), "semantic", len(semantic),
          "linked", len(linked), flush=True)
    forbidden = ["library.sampling", "library.wasm", "library.codebook"]
    forbidden.append("library.binary" if profile.name == "address" else "adapters.qristal")
    require(not any(m.startswith(tuple(forbidden)) for m in ws.built), "unexpected profile dependency")
    require(("GraphFace" in semantic) == (profile.name == "address") and "GraphFace" not in linked,
            "unexpected upstream dependency")


def main(qristal):
    review = Review.load()
    prefix = installation(None, review)
    with tempfile.TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=prefix)
        items = list(changes())
        profile = review.profiles.select("change", CHANGE)
        requests = []
        for item in items:
            current, previous = item.goal.questions
            requests.append(dict(plan=item.source, current=current.raw.decode("ascii"),
                                 previous=previous.raw.decode("ascii") if previous else None,
                                 kind=item.goal.description["kind"], typesOnly=False))
        inspect(ws, profile.verifier, profile, requests)
        reports = evidence.run(ws, items)
        require(len(reports) == 4 and all(r["approved"] for r in reports), "failed change example")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as upstream:
        path = Path(upstream) / "GraphFace.lean"
        path.write_bytes(review.upstream(qristal, "GraphFace"))
        ws = Workspace(review, Path(tmp), installed=prefix, approved_imports=Path(upstream))
        selection = Selection.read(ROOT / "goals/address/roots.json", review)
        profile = review.profiles.select(selection.profile, selection.schema)
        graph = Project.read(ROOT / "contracts/address/project.json", selection)
        address = [Submission(selection, graph)]
        inspect(ws, profile.project, profile, arguments(profile.project, address, review))
        (report, _), = run(ws, address)
        require(report["approved"], "failed address example")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qristal", type=Path, required=True)
    main(parser.parse_args().qristal)
