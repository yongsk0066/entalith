"""Independent goals, closed upstream imports and the third project driver."""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/address")]
import chart
from address import AddressGoal
from goals import Goal
import project_packet as packet
from project_files import Project, Selection
from projects import Submission, run
from replay import ImportsRequired, Review, ReviewError, Workspace, digest, installation

REPO = None
PLAN = ROOT / "contracts/address/project.json"
ROOTS = ROOT / "goals/address/roots.json"


def sample():
    selected = Selection.read(ROOTS)
    return Submission(selected, Project.read(PLAN, selected))


def edit(item, module, old, new):
    plans = list(item.project.sources)
    if old not in plans[module]:
        raise AssertionError(old)
    plans[module] = plans[module].replace(old, new, 1)
    return replace(item, project=replace(item.project, sources=tuple(plans)))


def question(item, **changes):
    root, = item.selected.roots
    changed = replace(root, goal=AddressGoal(root.goal.description | changes))
    return replace(item, selected=replace(item.selected, roots=(changed,)))


class Questions(unittest.TestCase):
    def test_bounds(self):
        item = sample()
        raw = item.selected.roots[0].goal
        self.assertEqual(raw.expected["query"], {"vertex": 3, "fixed": False})
        with self.assertRaisesRegex(ValueError, "require project"):
            Goal.from_file(raw.raw)
        for changes in [dict(vertex=True), dict(vertex=25), dict(run=3), dict(build="0"*63),
                        dict(revision="g"*40), dict(erasures=[841]), dict(anchor=-1), dict(excess=64),
                        dict(rows=[]), dict(both="1"*26), dict(fixed=0), dict(x={}), dict(policy="skip")]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                question(item, **changes)
        for invalid in [raw.raw.replace(b'"vertex":3', b'"vertex":3e0'),
                        raw.raw.replace(b'"vertex":3', b'"vertex":3,"vertex":3')]:
            with self.assertRaises(ValueError):
                AddressGoal.from_file(invalid)

    def test_no_import_authority(self):
        review = Review.load()
        with self.assertRaisesRegex(ImportsRequired, "GraphFace"):
            packet.dependencies(review, sample().selected)
        with self.assertRaisesRegex(ReviewError, "GraphFace"):
            packet.dependencies(review, sample().selected, upstream=lambda _: b"import Std\n")
        completed = subprocess.run([sys.executable, "-ISB", ROOT / "bin/entalith", "project", PLAN,
                                    "--expect", ROOTS, "--json"], capture_output=True, timeout=30)
        self.assertEqual(completed.returncode, 3)
        refused = json.loads(completed.stdout)
        self.assertIn("--imports", refused["reason"])
        self.assertFalse(refused["approved"])


class Proofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if REPO is None:
            raise unittest.SkipTest("supply --qristal for the pinned GraphFace proofs")
        cls.review = Review.load()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.sources = Path(tmp.name) / "pinned"
        cls.sources.mkdir()
        (cls.sources / "GraphFace.lean").write_bytes(cls.review.upstream(REPO, "GraphFace"))
        cls.ws = Workspace(cls.review, Path(tmp.name), installed=installation(None, cls.review),
                           approved_imports=cls.sources)
        cls.item = sample()

    def test_closed_and_replayed(self):
        root = self.item
        fixed = question(edit(edit(root, 1, "movable", "fixed"), 1, "vertex 3", "vertex 2"),
                         vertex=2, fixed=True)
        # A different base and a different grouping witness still give
        # the same status. The question and evidence have separate lives.
        shifted = question(edit(edit(root, 0, "anchor 0", "anchor 1"), 1, "anchor 0", "anchor 1"), anchor=1)
        spare = edit(root, 0, "reps 2 0 3;", "reps 2 0 2;")
        batch = [root, fixed, shifted, spare]
        reports = [r for r, _ in run(self.ws, batch)]
        for r in reports:
            self.assertTrue(r["approved"], r.get("reason"))
            self.assertEqual(r["environment"]["files"]["GraphFace.lean"],
                             self.review.lock["qristal"]["modules"]["GraphFace"])
            for m in r["modules"]:
                self.assertEqual(m["report"]["axioms"], ["propext", "Quot.sound"])
        def identity(name):
            return [r["modules"][-1][name + "_sha256"] for r in reports]
        a, b, c, d = identity("statement")
        self.assertEqual(a, d)
        self.assertEqual(len({a, b, c}), 3)
        self.assertEqual(len(set(identity("proof"))), 4)
        data = packet.pack(root.selected, root.project, reports[0])
        with self.assertRaises(ReviewError):
            packet.for_audit(data, self.review, fixed.selected, None)
        with self.assertRaises(ReviewError):
            packet.for_audit(data, self.review, root.selected, spare.project)
        previous = replace(root, previous=data)
        (again, work), = run(self.ws, [previous], share=False, intern=False)
        self.assertEqual(work["recipes"], [])
        self.assertEqual(packet.pack(root.selected, root.project, again), data)

    def test_independent_handoff_and_missing_installation(self):
        with tempfile.TemporaryDirectory() as folder:
            other = Path(folder)
            copied = other / "GraphFace.lean"
            copied.write_bytes((self.sources / copied.name).read_bytes())
            cli = [ROOT / "bin/entalith"]
            cmd = dict(project=str(PLAN), expect=str(ROOTS))
            def send(proc, **extra):
                proc.stdin.write(json.dumps(cmd | extra).encode("ascii") + b"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())

            with subprocess.Popen([*cli, "session", "--json", "--imports", other],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=other) as proc:
                first = send(proc, bundle="packet")
                second = send(proc)
                self.assertTrue(first["report"]["approved"], first)
                self.assertEqual(first["report"].pop("bundle_sha256"), digest((other / "packet").read_bytes()))
                self.assertEqual(first["report"], second["report"])
                self.assertFalse(second["build"]["compiled"])
                self.assertIn("GraphFace", second["build"]["restored"])
                copied.unlink()
                lost = send(proc, bundle="new")
                self.assertTrue(lost["closed"])
                self.assertFalse(lost["report"]["approved"])
                self.assertFalse((other / "new").exists())
                self.assertIn("regular import file", lost["report"]["reason"])
                self.assertEqual(proc.wait(timeout=10), 3)
            result = subprocess.run([*cli, "audit-project", "packet", "--json", "--source", PLAN,
                                     "--imports", self.sources, "--expect", ROOTS], cwd=other,
                                    capture_output=True, timeout=240)
            self.assertEqual(result.returncode, 0, result.stdout or result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "AUDITED")

    def test_synthetic_star(self):
        # Same profile dimensions, different graph. Each leaf contributes
        # its own weight times the absolute change from its relative optimum.
        pin = self.item.selected.roots[0].goal.description["revision"]

        def star(weight, revision=pin):
            points = [[int(i == 3)] * 2 for i in range(25)]
            rows = [[i, 0, v, *points[v], weight if v == 3 else 8, 0, 0]
                    for i, v in enumerate([*range(1, 25), 1, 2, 4])]
            # Only leaf 3 has a single edge of weight 5 or 6. The
            # budget is 5. At cost 5 the origin is a rival on either axis.
            fixed = weight > 5
            mask = "1" * 25 if fixed else "1110" + "1" * 21
            axis = dict(groups=[2 if i == 3 else 1 for i in range(25)], mask=mask,
                        arcs=[[0, 4, 1, 2, weight], [3, 5, 2, 1, weight]])
            data = dict(positions=points, rows=rows, revision=revision, build="0" * 64,
                        x=axis, y=axis, both=mask, erasures=[] if fixed else [210, 211, 239, 240],
                        run=0, anchor=0, excess=5)
            selected = question(self.item, **data, vertex=3, fixed=fixed).selected
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "star"
                chart.project(folder, data, 3, fixed)
                return Submission(selected, Project.read(folder / "project.json", selected))

        movable, fixed, other_pin = star(5), star(6), star(6, "1" * 40)
        trials = [movable, fixed, other_pin]
        reports = [r for r, _ in run(self.ws, trials)]
        self.assertEqual([r["approved"] for r in reports], [True, True, False])
        self.assertIn("invalid revision", reports[-1]["reason"])
        for item, other, report in zip(trials[:2], [fixed, movable], reports[:2], strict=True):
            wire = packet.pack(item.selected, item.project, report)
            for mismatch in (other.selected, self.item.selected):
                with self.assertRaises(ReviewError):
                    packet.for_audit(wire, self.review, mismatch, None)
            submitted = packet.for_audit(wire, self.review, item.selected, None)
            (fresh, _), = run(self.ws, [Submission(item.selected, submitted)], share=False, intern=False)
            self.assertEqual(packet.pack(item.selected, submitted, fresh), wire)

    def test_direction_and_scope(self):
        base = self.item
        parallel = "row 1 0 2 0 1 2 0 0;\n  row 2 0 2 0 1 2 0 0;"
        swapped = "\n  ".join(reversed(parallel.split("\n  ")))
        raw = base.selected.roots[0].goal.description
        attempts = [
            ("missing reverse", edit(base, 0, "  arc 3 9 2 1 5;\n", "")),
            ("wrong slot", edit(base, 0, "arc 0 2", "arc 0 3")),
            ("wrong cap", edit(base, 0, "arc 3 9 2 1 5", "arc 3 9 2 1 6")),
            ("false alternative", edit(base, 0, "alternative 0 0 1 0", "alternative 0 0 1 1")),
            ("unjustified mark", edit(base, 0, "y mask 1110", "y mask 1111")),
            ("no witness", edit(base, 0, "x mask 1111", "x mask 1110")),
            ("intersection", edit(base, 0, "both 1110", "both 1111")),
            ("cell", edit(base, 0, "239 240;", "239 241;")),
            ("tag collision", edit(base, 0, "row 1 0 2", "row 2 0 2")),
            ("tag permutation", edit(base, 0, parallel, swapped)),
            ("weight", edit(base, 0, "1 1 6 0 n1", "1 1 7 0 n1")),
            ("dual", edit(base, 0, "1 1 6 0 n1", "1 1 6 0 0")),
            ("altered pin", edit(base, 0, raw["revision"], "1"*40)),
            ("another build", question(base, build="0"*64)),
            ("run", question(base, run=1)),
            ("point", question(base, vertex=2)),
            ("budget", question(base, excess=4)),
            ("another anchor", question(base, anchor=2)),
            ("false answer", question(edit(base, 1, "movable", "fixed"), fixed=True)),
            ("wrong import", edit(base, 1, "Seam, bound", "Seam, witness")),
            ("not a proof", edit(base, 1, "locate(chart)", "locate(corner)")),
            ("unsupported", edit(base, 0, "point 0 0", "point 0 n0")),
        ]
        results = run(self.ws, [item for _, item in attempts])
        for (label, _), (report, _) in zip(attempts, results, strict=True):
            with self.subTest(case=label):
                self.assertFalse(report["approved"])
                self.assertNotEqual(report["code"], 0)
                if label in {"missing reverse", "false alternative", "unjustified mark"}:
                    self.assertIn("y axis", report["reason"])
                if label in {"tag permutation", "another build"}:
                    self.assertEqual(report["first"]["premise"], "Seam.bound")
                if label == "false answer":
                    self.assertIn("selected status", report["reason"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qristal", type=Path)
    args, rest = p.parse_known_args()
    REPO = args.qristal
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
