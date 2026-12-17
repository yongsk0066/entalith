"""Keep negative outcomes and explanations independent of the timing record."""
import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import APP, POLICY, Goal, Review, canonical, digest, expected, solution, validate_attempt
from matched import bound_stages, check_header, inventory
from receipts import controls, historical, score


class Receipt(unittest.TestCase):
    def test_tables_follow_their_recording(self):
        from timing_tables import check, seconds, table

        with TemporaryDirectory() as tmp:
            record = Path(tmp) / "trial.jsonl"
            page = Path(tmp) / "study.md"
            first = table("Edit | Time", [("Repair", seconds(1_000_000_000))])
            second = table("Tool | Change", [("Lean", seconds(-500_000_000))])
            source = f"[First](trial.jsonl)\n\n{first}\n\n{second}\n"
            page.write_text(source, encoding="utf-8")
            check(page, record, first, second)
            for altered in (source.replace("1.000", "1.001"), source + source,
                            source.replace(second, f"[Other](other.jsonl)\n\n{second}")):
                page.write_text(altered, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "trial.jsonl"):
                    check(page, record, first, second)

    def test_clock_inventory(self):
        folder = Path(__file__).resolve().parent
        prior = json.loads((folder / "matched.jsonl").read_bytes().splitlines()[0])
        prior.pop("id")
        check_header(prior)
        pin = inventory()
        header = dict(prior, format="entalith.preparation/2", host=pin)
        check_header(header)
        other = dict(header, host="0"*64)
        check_header(other, "0"*64)
        for data, choice in ((prior, pin), (other, None), (dict(prior, host=pin), None),
                             (dict(header, format="future"), pin), (dict(header, host=""), "")):
            with self.assertRaises(ValueError):
                check_header(data, choice)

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

    def test_interface_follows_review(self):
        from compatibility import API, PIN, ROOT, approved, check_interface

        files = approved(ROOT, PIN)
        check_interface(API, files)
        for field, mutation in (
                ("format", "entalith.interfaces/2"),
                ("status", "released"),
                ("selection", API["selection"] | {"exact_roots": API["selection"]["roots"]}),
                ("selection", API["selection"] | {"scope": "entalith.reads/99"}),
                ("project_proof", API["proof"]),
                ("exit_codes", API["exit_codes"] | {"approved": False}),
                ("project_profiles", API["project_profiles"] + ["wasm"]),
                ("single_profiles", API["single_profiles"] + ["address"]),
                ("observation_claims", ["preserve"])):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "incompatible interface"):
                check_interface(API | {field: mutation}, files)

    def test_historical(self):
        historical()

    def test_endpoint_agreement(self):
        lines = Path(__file__).with_name("reference.jsonl").read_bytes().splitlines()
        changed = 0
        for i, e in enumerate(map(json.loads, lines)):
            if e.get("task") == ["join", "lean", "base"] and e["operation"] in ("issue", "receive"):
                # Both sides agree within this arm. The two tools now differ.
                e["details"]["axioms"].remove("propext")
                del e["id"]
                e["id"] = digest(canonical(e))
                lines[i] = canonical(e)
                changed += 1
        self.assertEqual(changed, 2)
        with self.assertRaisesRegex(ValueError, "different endpoints"):
            score(lines)

    def test_stage_timing(self):
        setups = dict(total_ns=10, acquire_ns=1, environment_ns=3, prepare_ns=6)
        bound_stages(setups, 12)
        for changed in (dict(prepare_ns=7), dict(acquire_ns=True), dict(other_ns=0)):
            with self.assertRaisesRegex(ValueError, "stage timing"):
                bound_stages(setups | changed, 12)
        rows = Path(__file__).with_name("matched.jsonl").read_bytes().splitlines()
        handoff = next(r for r in map(json.loads, rows) if r.get("route") == "C")
        by_name = {e["operation"]: e for e in handoff["entries"]}
        for name in ("issue", "receive"):
            event = by_name[name]
            elapsed = event["end"] - event["start"]
            stats = handoff["timing"][name]["stats"]
            bound_stages(stats, elapsed, event=event)
            with self.assertRaisesRegex(ValueError, "stage report"):
                bound_stages(stats | dict(installation_ns=0), elapsed, event=event)
            with self.assertRaisesRegex(ValueError, "stage timing"):
                bound_stages(stats, stats["total_ns"] - 1, event=event)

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
