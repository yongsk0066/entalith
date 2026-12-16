"""Check timing and line-count rules without relying on an observed winner."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from effort import HERE, ORDER, changes, compare, review, timeline


def example(**kw):
    return dict(dict(case="join-ent-one", released="2026-12-16T10:00:00Z",
                     submitted="2026-12-16T10:10:40.501Z", delivered="2026-12-16T10:12:00Z",
                     decided="2026-12-16T10:13:00Z", correct=True, assisted=False), **kw)


class Cost(unittest.TestCase):
    def test_intervals(self):
        result = timeline(example())
        self.assertTrue(result["matched"])
        self.assertEqual([result[f"{k}_ms"] for k in ("author", "handoff", "recipient", "wall")],
                         [640501, 79499, 60000, 780000])
        for change in (dict(assisted=True), dict(correct=False)):
            self.assertFalse(timeline(example(**change))["matched"])
        for change in (dict(delivered="2026-12-16T10:10:40Z"),
                       dict(released="2026-12-16T10:01:00")):
            with self.assertRaises(ValueError):
                timeline(example(**change))

    def test_timeouts(self):
        for task, hour in (("one", 11), ("base", 12)):
            date = "2026-12-16T%d:00:00" % hour
            data = example(case="registry-lean-" + task, decided=date + "Z")
            self.assertTrue(timeline(data)["matched"])
            data.update(decided=date + ".001Z")
            late = timeline(data)
            self.assertEqual(late["charged_ms"], (hour - 10) * 3600000)
            self.assertTrue(late["timeout"])
            self.assertFalse(late["matched"])

    def test_pairing(self):
        rows = {key: dict(matched=True, charged_ms=20) for key in ORDER}
        for task, cost in zip(("base", "one", "two"), (25, 17, 21)):
            rows[f"join-ent-{task}"]["charged_ms"] = cost
        result = compare(rows)
        self.assertEqual(result["join"]["median_change_ms"], {"ent": 19, "lean": 20})
        self.assertEqual(result["join"]["ent_minus_lean_ms"], [5, -3, 1])
        self.assertEqual(result["join"]["pairs_to_recover_initial_gap"], 3)
        self.assertIsNone(result["registry"]["pairs_to_recover_initial_gap"])
        rows["join-lean-two"]["matched"] = False
        self.assertIsNone(compare(rows)["join"]["pairs_to_recover_initial_gap"])

    def test_trial_integrity(self):
        original = json.loads((HERE / "trials.json").read_bytes())
        folder = HERE / "submissions"
        self.assertEqual(review(original, folder), json.loads((HERE / "effort.json").read_bytes()))
        for change in ({"role": "other"}, {"elapsed_ms": -1}, {"elapsed_ms": 0}, {"code": False},
                       {"goal": "0" * 64}, {"source": "0" * 64}, {"issued": "0" * 64}):
            rows = deepcopy(original)
            rows[0]["attempts"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(rows, folder)
        for mode in ("reordered", "post-submission", "missing-author-audit", "no-stale-check"):
            rows = deepcopy(original)
            if mode == "reordered":
                rows[0]["attempts"].reverse()
            elif mode == "post-submission":
                rows[0]["submitted"] = rows[0]["attempts"][0]["end"]
            elif mode == "missing-author-audit":
                del rows[0]["attempts"][1]
            else:
                rows[1]["attempts"].pop(0)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                review(rows, folder)

    def test_record_conflict(self):
        source = HERE / "submissions/join-ent-two/pair.json"
        goal = HERE / "join/two/goal.json"
        with TemporaryDirectory() as home:
            out = Path(home) / "try"
            args = [sys.executable, "-ISB", HERE / "attempt.py", "conflict", source,
                    "--expect", goal, "--log", out]
            run = subprocess.run(args, capture_output=True, check=True, timeout=30)
            result = json.loads((out / "attempt.json").read_bytes())
            self.assertEqual((result["mode"], result["code"]), ("conflict", 0))
            self.assertIn(b"CONFLICT", run.stdout)
            self.assertEqual((out / "stdout").read_bytes(), run.stdout)
            self.assertEqual((out / "stderr").read_bytes(), run.stderr)
            for name, path in (("candidate.json", source), ("goal.json", goal)):
                self.assertEqual((out / name).read_bytes(), path.read_bytes())
                self.assertEqual(result["inputs"][name], sha256(path.read_bytes()).hexdigest())

    def test_incomplete_drafts(self):
        for lean, first, marker in [(False, "module A;", "  claim x;"),
                                    (True, "namespace Study", "  private theorem Study.result : True := .intro")]:
            with self.subTest(lean=lean):
                self.assertEqual(changes("", [first], lean)["attempted"], dict(all=1, proof=0))
                complete = first + "\n" + marker
                self.assertEqual(changes("", [first, complete], lean)["attempted"], dict(all=2, proof=1))
        source = "  private def w: Entalith.Observation.Witness:=\n    ready\n  end Study\n"
        counts = changes("", [source], True)["final"]
        self.assertEqual((counts["proof"], counts["including_witness"]), (0, 2))

    def test_edits(self):
        first = "module A;\nclaim a;\nconclude a;\n"
        second = "-- one\nmodule A;\nclaim b;\n\nclaim c;\nconclude c;\n"
        final = "module B;\nclaim a;\nconclude a;\n"
        result = changes(first, [second, second, final], False)
        self.assertEqual(result["attempted"], dict(all=7, proof=6))
        self.assertEqual((result["final"]["all"], result["final"]["proof"]), (1, 0))
        self.assertEqual(changes(first, [first], False)["attempted"]["all"], 0)
        lean = "namespace Study\n\ntheorem result : True := .intro\nend Study\n"
        self.assertEqual(changes("", [lean], True)["attempted"], dict(all=3, proof=1))
        base = "def w : Witness :=\n  ready\n" + lean
        alternative = base.replace("ready", "changed")
        metrics = changes(base, [alternative], True)["final"]
        self.assertEqual((metrics["proof"], metrics["including_witness"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
