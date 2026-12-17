"""Keep negative outcomes and explanations independent of the timing record."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import APP, POLICY, Goal, Review, canonical, digest, expected, solution, validate_attempt
from receipts import controls, historical, score


class Receipt(unittest.TestCase):
    def test_explanation(self):
        rows = controls()
        self.assertEqual(len(rows), 8)
        for right, wrong in zip(rows[::2], rows[1::2], strict=True):
            self.assertTrue(right["explained"] and not wrong["explained"])
            self.assertTrue(right["conflict"] and wrong["conflict"])
            self.assertEqual([k for k in right if right[k] != wrong[k]], ["claim", "explained"])

    def test_stage(self):
        old = solution("join", "ent", "base").read_bytes()
        goal = Goal.from_file((APP / "join/one/goal.json").read_bytes())
        review = Review.load()
        valid = dict(policy=POLICY, source_sha256=digest(old), goal_sha256=goal.identity,
                     review_sha256=review.identity, lean=review.lock["lean_commit"],
                     approved=False, status="REJECTED", code=1, reason=expected("join", "one", "ent")[1])

        def check(raw):
            return validate_attempt("join", "one", "ent", old, goal, review, 1, raw, stale=True)
        self.assertEqual(check(canonical(valid))["stage"], "contract.epoch")
        for update in (dict(goal_sha256=digest(goal.raw)), dict(source_sha256="0"*64),
                       dict(reason="invalid syntax"), dict(code=True), dict(code=3), dict(code=0),
                       dict(approved=True), dict(status="INVALID"), dict(review_sha256="0"*64),
                       dict(policy="experimental")):
            with self.subTest(update=update), self.assertRaises(ValueError):
                check(canonical(valid | update))

    def test_historical(self):
        historical()

    def test_attempt_boundaries(self):
        lines = Path(__file__).with_name("reference.jsonl").read_bytes().splitlines()
        self.assertEqual(len(score(lines)), 12)
        i = next(j for j, line in enumerate(lines) if json.loads(line).get("operation") == "stale")
        event = json.loads(lines[i])
        for update in (dict(code=3), dict(goal_sha256="1"*64), dict(stage="parser"),
                       dict(source_sha256="0"*64), dict(reason="other")):
            # Recompute the id too. A valid digest alone must not pass.
            bad = copy.deepcopy(event)
            bad["details"].update(update)
            del bad["id"]
            bad["id"] = digest(canonical(bad))
            with self.assertRaises(ValueError):
                score(lines[:i] + [canonical(bad)] + lines[i+1:])
        for replacement in ([], [lines[i], lines[i]], [lines[i+1]]):
            with self.assertRaises(ValueError):
                score(lines[:i] + replacement + lines[i+1:])


if __name__ == "__main__":
    unittest.main()
