"""Compare the three measured calls, the data profile and clean evidence replay."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chart
import project_packet as packet
from project_files import Project, Selection
from projects import Submission, run
from receipt import read, require
from replay import Review, ReviewError, Workspace, digest, installation


def questions(record, folder):
    # The schedule fixes two separate questions before reading their masks.
    for run_id in range(3):
        for vertex in (2, 3):
            expected = vertex == 2 or run_id == 2
            root = folder / f"select{run_id}_{vertex}"
            chart.questions(root, chart.request(record, run_id), vertex, expected)
            yield Selection.read(root / "roots.json")


def submissions(record, folder, selected):
    for chosen in selected:
        goal = chosen.roots[0].goal.description
        plan = folder / f"plan{goal['run']}_{goal['vertex']}"
        chart.project(plan, chart.request(record, goal["run"]), goal["vertex"], goal["fixed"])
        yield Submission(chosen, Project.read(plan / "project.json", chosen))


def installed(review, parent, name, inputs):
    work = parent / name
    work.mkdir()
    return Workspace(review, work, installed=installation(None, review), approved_imports=inputs)


def check(capture, expected, repo):
    review = Review.load()
    raw, _ = read(capture, review, expected)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        inputs = folder / "upstream"
        inputs.mkdir()
        (inputs / "GraphFace.lean").write_bytes(review.upstream(repo, "GraphFace"))
        chosen = list(questions(raw, folder))
        supplied, _ = read(capture, review, expected)
        items = list(submissions(supplied, folder, chosen))
        results = run(installed(review, folder, "issuer", inputs), items)
        incoming, packets, rows = [], [], []
        for item, (report, _) in zip(items, results, strict=True):
            require(report["approved"], report.get("reason"))
            wire = packet.pack(item.selected, item.project, report)
            packets.append(wire)
            body = packet.for_audit(wire, review, item.selected, None)
            incoming.append(Submission(item.selected, body))
            graph, root = report["modules"]
            target = root["target"]["request"]
            require(graph["report"]["model"]["target"] == target, "different graph")
            require(root["report"]["axioms"] == ["propext", "Quot.sound"], "axioms")
            rows.append(dict(run=target["run"], **root["target"]["query"],
                             arcs=[len(target[b]["arcs"]) for b in ("x", "y")],
                             fixed_vertices=target["both"].bit_count(), erased=target["erasures"],
                             closure=len(root["report"]["dependencies"]), bytes=len(wire),
                             packet=digest(wire), statement=root["statement_sha256"]))
        audits = run(installed(review, folder, "recipient", inputs), incoming, share=False, intern=False)
        refused = 0
        for item, wire, (audit, _) in zip(incoming, packets, audits, strict=True):
            require(packet.pack(item.selected, item.project, audit) == wire, "fresh replay differs")
            for other in chosen:
                if other == item.selected:
                    continue
                try:
                    packet.for_audit(wire, review, other, None)
                except ReviewError:
                    refused += 1
                else:
                    raise AssertionError("a different selection reused approval")
        require(refused == 30, "selection changes")
        require(len(set(row["statement"] for row in rows)) == 6, "missing root field")
        return dict(review=review.identity, manifest=expected, build=f"{raw['build']:x}"[1:],
                    results=rows, wrong_selection_refused=refused)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture", type=Path, required=True)
    p.add_argument("--expect", required=True)
    p.add_argument("--qristal", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(check(a.capture, a.expect, a.qristal), sort_keys=True))
