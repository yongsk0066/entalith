"""Independently audit consumer images and challenge the argument and frame."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/application/registry")]
from components import images
from evidence import Packet, Submission, pack, run
from goals import Goal
from replay import Review, ReviewError, Workspace, digest, installation


def item(image):
    source = (ROOT / "contracts/filter" / (image.stem + ".ent")).read_text()
    goal = Goal.from_file((ROOT / "goals/filter" / (image.stem + ".json")).read_bytes())
    return Submission(goal, source, image.read_bytes())


class Consumer(unittest.TestCase):
    def test_trace_and_refusals(self):
        review = Review.load()

        def check(batch):
            with tempfile.TemporaryDirectory() as dest:
                return run(Workspace(review, Path(dest), installed=installation(None, review)), batch)

        with tempfile.TemporaryDirectory() as work:
            good = list(map(item, images(Path(work))))
        attempts = []
        for entry in good:
            question = entry.goal.description
            with self.assertRaisesRegex(ValueError, "ABI"):
                Goal(question | dict(abi="i64_i32_to_i32"))
            with self.assertRaisesRegex(ReviewError, "SHA-256"):
                replace(entry, artifact=entry.artifact[:-1]).request(review)
            # The data, contract and goal all request the same changed state.
            # Refusal must come from executing the exact image.
            for field, before, after in [(-1, "equals 39", "equals 38"),
                                         (1, "call 66", "call 67")]:
                events = [row.copy() for row in question["events"]]
                if field == -1:
                    events[-1][-1] = 38
                    source = entry.source.rsplit(before, 1)
                    self.assertEqual(len(source), 2)
                    plan = after.join(source)
                else:
                    events[1][1] = 67
                    plan = entry.source.replace(before, after, 1)
                attempts.append(Submission(Goal(question | dict(events=events)), plan, entry.artifact))
            # Change the final binary operation and reselect the new image.
            altered = entry.artifact.replace(b"\x71\x0b", b"\x72\x0b").replace(b"\x73\x45", b"\x72\x45")
            self.assertNotEqual(altered, entry.artifact)
            attempts.append(Submission(Goal(question | dict(image_sha256=digest(altered))),
                                       entry.source, altered))
        results = check(good + attempts)
        incoming = []
        for i, entry in enumerate(good):
            self.assertTrue(results[i]["approved"], results[i].get("reason"))
            data = pack(entry, results[i])
            with self.assertRaisesRegex(ReviewError, "artifact"):
                Packet.read(review, entry.goal, data, artifact=good[1-i].artifact)
            incoming.append(Packet.read(review, entry.goal, data,
                                        source=entry.source, artifact=entry.artifact))
        for failure in results[len(good):]:
            self.assertFalse(failure["approved"])
            self.assertEqual(failure["code"], 1, failure.get("reason"))
        actual = check([p.item for p in incoming])
        for packet, report in zip(incoming, actual, strict=True):
            self.assertEqual(packet.compare(report)["status"], "AUDITED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
