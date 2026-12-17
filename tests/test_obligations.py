"""Differential against fresh kernel reports. Analysis alone can never pass a proof."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from evidence import Packet, Submission, pack, run
from frontend import Analyzer, Prepared
from goals import Goal, canonical
from repair.service import preview
from repair.surface import Source
from replay import Review, Workspace, digest, installation
from server.submission import Runner, Selection

APP = ROOT / "experiments/application"
PREPARED = None


class Obligations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = Review.load()
        cls.prefix = installation(None, cls.review)
        cls.prepared = Prepared.load(cls.review, PREPARED, cls.prefix)
        cls.runner = Runner(cls.review, cls.prefix, None)

    def test_full_replay(self):
        async def analyze(worker):
            checked, conflicts = [], []

            async def visit(text, goal, expected):
                item = Submission(goal, text)
                view = await worker.query(text, item.request(self.review))
                src = Source(text, view)
                checked.append((item, src, expected))
                return src.graph

            for domain, branch, bit, row in (("join", "hit", 2, 6), ("registry", "token", 0, 4)):
                base = APP / f"submissions/{domain}-ent-base/proof.ent"
                before = APP / domain / "base/goal.json"
                old = Goal.from_file(before.read_bytes())
                text = base.read_text("ascii")
                graph = await visit(text, old, 0)
                self.assertEqual(graph.steps[-1].inputs, (0,))
                self.assertEqual(graph.at(branch, "equation", row)["line"], 5+row)
                witness = text.index("witness ") + len("witness ")
                bad = text[:witness] + str(1-int(text[witness])) + text[witness+1:]
                untrue = await visit(bad, old, 1)
                self.assertEqual(untrue.state, "assembled")
                self.assertNotEqual(graph.source, untrue.source)
                missing = text.replace("agree(fixed)", "agree(missing)")
                broken = await visit(missing, old, 3)
                self.assertIn("unresolved", {r["resolution"] for r in broken.references})
                for case, suffix in (("one", "repair"), ("two", "loss")):
                    raw = APP / domain / case / "goal.json"
                    now = Goal.from_file(raw.read_bytes())
                    await visit(text, now, 1)
                    model = ROOT / f"contracts/changes/{domain}-{suffix}.ent"
                    opened = model.read_text("ascii")
                    gap = await visit(opened, now, 2)
                    self.assertEqual(next(gap.gaps())[1]["slot"], branch)
                    selection = Selection("repair", model, str(raw), None, None, base, before)
                    capture = self.runner.capture(selection, opened)
                    result = await preview(worker, self.runner, capture, generate=True)
                    report = result.describe()
                    self.assertFalse(report["approved"])
                    self.assertEqual(report["obligations"], gap.describe(now, self.review.identity))
                    effect, = report["impact"]["branches"]
                    self.assertEqual(effect["previous_consumers"], list(graph.consumers(branch)))
                    delta = effect["changed"][0]
                    self.assertEqual(delta["previous_span"], graph.at(branch, "equation", delta["row"]))
                    spec = Selection.parse(self.review, "repair", dict(
                        uri=base.as_uri(), expect=str(raw), previousExpect=str(before), refresh=True))
                    inputs = self.runner.capture(spec, text)
                    refreshed = await preview(worker, self.runner, inputs, generate=True)
                    answer = refreshed.describe()
                    self.assertEqual(answer["source_sha256"], digest(base.read_bytes()))
                    self.assertEqual(answer["impact"]["origin"]["current_question_bytes_sha256"],
                                     digest(raw.read_bytes()))
                    self.assertEqual(answer["impact"]["origin"]["model_source_sha256"],
                                     answer["obligations"]["source_sha256"])
                    self.assertFalse(answer["approved"])
                    self.assertEqual(answer["obstruction"], report["obstruction"])
                    if case == "one":
                        replacement, = refreshed.proposals
                        self.assertEqual(refreshed.resolve(replacement.key, inputs.identity), replacement)
                        with self.assertRaises(ValueError):
                            refreshed.resolve(replacement.key, capture.identity)
                        updated = await visit(replacement.text, now, 0)
                        self.assertEqual([s.application["label"] for s in updated.steps],
                                         [s.application["label"] for s in graph.steps])
                        proposal, = result.proposals
                        new = await visit(proposal.text, now, 0)
                        self.assertGreaterEqual(len(new.steps), 2)
                    else:
                        self.assertEqual(effect["lost_premises"], [dict(bit=bit, previous_rows=[row])])
                        self.assertEqual(result.obstruction["kind"], "conflict")
                        conflicts.append(Submission(now.assess("conflict"), canonical(result.obstruction).decode()))
            return checked, conflicts

        async def collect():
            worker = Analyzer(self.prepared)
            try:
                return await analyze(worker)
            finally:
                await worker.close()

        cases, conflicts = asyncio.run(collect())
        packets = []
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(self.review, Path(tmp), installed=self.prefix)
            reports = run(ws, [item for item, _, _ in cases])
            for (item, src, expected), report in zip(cases, reports, strict=True):
                self.assertEqual(report["code"], expected, report.get("reason"))
                src.graph.compare(report, item.goal, self.review.identity)
                if "model" in report:
                    self.assertEqual(report["model"], src.data["model"])
                if expected == 0:
                    packets.append((item, pack(item, report)))
                    altered = dict(report, derivation=list(reversed(report["derivation"])))
                    with self.assertRaisesRegex(ValueError, "ordered"):
                        src.graph.compare(altered, item.goal, self.review.identity)
                with self.assertRaisesRegex(ValueError, "inputs"):
                    src.graph.compare(report, item.goal, "0"*64)
            for item, report in zip(conflicts, run(ws, conflicts), strict=True):
                self.assertTrue(report["approved"])
                packets.append((item, pack(item, report)))
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(self.review, Path(tmp), installed=self.prefix)
            split = len(packets) - len(conflicts)
            for group in (packets[:split], packets[split:]):
                decoded = [Packet.read(self.review, i.goal, p, source=i.source) for i, p in group]
                replies = run(ws, [p.item for p in decoded])
                for packet, report in zip(decoded, replies, strict=True):
                    self.assertEqual(packet.compare(report)["status"], "AUDITED")
        self.assertEqual(len(packets), 8)
        print(len(cases), "assembly comparisons,", len(packets), "packets audited")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepared", type=Path, required=True)
    opts, rest = parser.parse_known_args()
    PREPARED = opts.prepared.resolve()
    unittest.main(argv=sys.argv[:1]+rest, verbosity=2)
