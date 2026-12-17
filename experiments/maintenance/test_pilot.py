"""Synthetic checks and mutations of copies. These data never enter a measurement."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import human
import pilot


class Statistic(unittest.TestCase):
    def setUp(self):
        # Each Entalith change costs less here. Times are arbitrary milliseconds.
        self.blocks = {}
        for subject in pilot.TASKS:
            for pair in pilot.COMPARISONS:
                for arm in pair:
                    self.blocks[subject, arm] = {
                        key: dict(ms=100 if arm == pair[0] else 110, eligible=True, setup=40, kind=kind)
                        for key, kind in zip(("base", "x", "y"), ("unique", "unique", "conflict"))}

    def test_rule(self):
        text = pilot.tables(self.blocks)
        for section in text.split("\n\n"):
            self.assertEqual(len(set(row.count("|") for row in section.splitlines())), 1)
        self.assertEqual(text.count(" met "), 4)
        self.blocks["north/join", "GE"]["x"]["eligible"] = False
        text = pilot.tables(self.blocks)
        self.assertEqual(text.count(" open "), 1)
        self.assertIn("3/4", text)

    def test_aggregate_and_one_pack_can_disagree(self):
        # Three gains and one larger loss. A negative global median is insufficient.
        self.blocks["north/literal", "GE"]["x"]["ms"] = 200
        text = pilot.tables(self.blocks)
        self.assertIn("| GE vs LG | literal | 4/4 | -0.010 |", text)
        self.assertEqual(text.count(" open "), 1)

    def test_one_change_kind_breaks_even(self):
        self.blocks["north/join", "EX"]["x"]["ms"] = 110
        self.blocks["south/join", "EX"]["x"]["ms"] = 110
        self.assertEqual(pilot.tables(self.blocks).count(" open "), 1)

    def test_cumulative_uses_real_order(self):
        a = self.blocks["south/literal", "GE"]
        a["base"]["setup"] = 90
        text = pilot.tables(self.blocks)
        self.assertIn("| -0.010 | -0.020 | -0.030 | +0.050 | +0.040 | +0.030 | +0.020 |", text)
        self.blocks["south/literal", "LG"] = {k: a[k] for k in ("base", "y", "x")}
        with self.assertRaisesRegex(ValueError, "order"):
            pilot.tables(self.blocks)

    def test_charged_totals(self):
        for block in self.blocks.values():
            for item in block.values():
                item.update(author=40, delivery=10, recipient=item["ms"]-50,
                            commands=38, collect=14, check=30)
        self.assertIn("| join | GE | 0.200 | 4/4 | 0.400 | 0.160 | 0.040 | 0.200 | "
                      "0.056 | 0.120 | 0.152 | 0.248 |", pilot.activity(self.blocks))
        item = self.blocks["north/join", "GE"]["y"]
        item["commands"] = 400
        with self.assertRaisesRegex(ValueError, "accounting"):
            pilot.activity(self.blocks)
        item.pop("commands")
        item.update(ms=3600000, eligible=False)
        self.assertIn("| join | GE | 0.200 | 3/4 | 3600.300 | — |", pilot.activity(self.blocks))
        self.blocks.pop(("north/join", "GE"))
        with self.assertRaisesRegex(ValueError, "denominator"):
            pilot.activity(self.blocks)

    def test_loss_costs(self):
        for block in self.blocks.values():
            block["y"].update(collect=20, commands=25)
        self.assertIn("| join | -0.020 | 0.050 | 0.040 | -0.030 | -0.070 |",
                      pilot.loss_costs(self.blocks))
        failed = self.blocks["south/join", "GE"]["y"]
        failed.update(commands=15)
        with self.assertRaisesRegex(ValueError, "accounting"):
            pilot.loss_costs(self.blocks)
        failed.update(eligible=False)
        self.assertIn("| join | — | — | — | — | — |", pilot.loss_costs(self.blocks))
        failed.update(kind="unique")
        with self.assertRaisesRegex(ValueError, "two matched"):
            pilot.loss_costs(self.blocks)

    def test_stale_attempts(self):
        data = pilot.read("trials.json")
        args = (pilot.read("oracle.json"), pilot.verify())
        row = data["trials"][1]
        calls = row["author"]["attempts"]
        stale, = [c for c in calls if c["mode"] == "stale"]
        # Neither a different file with the right exit nor the right file
        # with an unrelated exit establishes the required refusal.
        calls.append(dict(stale, source="0" * 64))
        stale["code"] = 2
        with self.assertRaisesRegex(ValueError, "stale refusal"):
            pilot.review(data, *args)
        stale["code"] = 1
        pilot.review(data, *args)
        calls[-1].update(code=0, binding_checked=False)
        with self.assertRaisesRegex(ValueError, "stale acceptance"):
            pilot.review(data, *args)

    def test_first_edit_uses_the_outcome(self):
        groups = pilot.read("order.json")
        controls = pilot.read("oracle.json")
        original = pilot.first_edits(groups, controls)
        self.assertEqual(original.count("3/3"), 4)
        # Reversing the first forks of two tasks preserves the mix of
        # labels but changes the outcome order.
        a, b = groups["1"][0], groups["1"][2]
        a[2], b[2] = b[2], a[2]
        changed = pilot.first_edits(groups, controls)
        self.assertIn("| 1 | yx xy xy yx | L R L R | 1/3 |", changed)
        self.assertEqual(changed.count("3/3"), 3)

    def test_primary_order_checks_the_pair(self):
        orders = [list(human.positions(i)) for i in range(8)]
        primary = [row for order in orders for row in human.primary_edits(order)]
        human.check_primary(primary)
        with self.assertRaisesRegex(AssertionError, "position"):
            human.check_primary(primary[1:])
        # This earlier design has equal marginal counts in every slot.
        # Within any one pair, the tool alone reveals which outcome comes first.
        old = [[(*item, k) for item, k in zip(row, sequence, strict=True)]
               for row in orders for sequence in ("RLLR", "LRRL") * 2]
        with self.assertRaisesRegex(AssertionError, "within pair"):
            human.check_primary(old)

    def test_attempts(self):
        data = pilot.read("trials.json")["trials"]
        self.assertIn("12 of 12 observed questions", pilot.attempts(data))
        calls = data[0]["author"]["attempts"]
        success = next(c for c in calls if c["mode"] == "observe")
        success["program"] = "0" * 64
        self.assertIn("11 of 12 observed questions", pilot.attempts(data))
        calls.append(dict(mode="arithmetic", code=1))
        self.assertIn("| LG | 57 | 24 | 1 | 8 | 0 | 0 | 16 | 8 | 1 |", pilot.attempts(data))

    def test_diagnosis(self):
        note = "conflict 10 01 row 7\nMeasurement.\n"
        record = dict(verdict="conflict", outputs=["01", "10"], first=7,
                      note_text=note, prediction_text="before\n",
                      note_sha256=sha256(note.encode()).hexdigest(),
                      prediction_sha256=sha256(b"before\n").hexdigest())
        pilot.check_record(record)
        for edit in (dict(note_text=note + "addition"), dict(first=6), dict(prediction_text="after"),
                     dict(outputs=["10", "11"])):
            with self.assertRaises(ValueError):
                pilot.check_record(record | edit)
        self.assertEqual(pilot.diagnosis("unique 101 row base")["first"], None)
        for bad in ("unique 0 1 row 2", "conflict 10 row 8", "unique maybe row 0"):
            with self.assertRaises(ValueError):
                pilot.diagnosis(bad)

    def test_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            part = root / "source"
            part.write_bytes(b"example")
            original = sha256(part.read_bytes()).hexdigest()
            self.assertEqual(pilot.check_kit(root, {"source": original}), 1)
            (root / "another").symlink_to(part)
            for wrong in ("absent", "another", str(part.resolve()), "../source"):
                with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                    pilot.check_kit(root, {wrong: original})
            part.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                pilot.check_kit(root, {"source": original})

    def test_sensitivity_keeps_original_decisions(self):
        for block in self.blocks.values():
            for item in block.values():
                item["after_prediction"] = item["ms"] - 5
        self.blocks["south/join", "LX"]["y"]["after_prediction"] = 65
        self.assertIn("EX vs LX | join | -0.010 | -0.010 | +0.010 | -0.010 | +0.010",
                      pilot.sensitivity(self.blocks))
        self.assertEqual(pilot.tables(self.blocks).count(" met "), 4)
        self.blocks["north/join", "LX"]["y"] = dict(ms=3600000, eligible=False)
        self.assertIn("EX vs LX | join | — | — | — | — | —", pilot.sensitivity(self.blocks))

    def test_union(self):
        self.assertEqual(pilot.union([(1, 10), (8, 15), (9, 11), (17, 20)]), 17)
        self.assertEqual(pilot.union([]), 0)

    def test_caps(self):
        row = dict(step="x", arm="GE", label="north/join", status="timeout", correct=False,
                   assisted=False, comparable=False, false_approval=False, failure="no decision",
                   released="2025-01-01T00:00:00.000+00:00", end="2025-01-01T01:03:00.000+00:00")
        self.assertEqual(pilot.event(row, {}, {}), dict(ms=3600000, eligible=False))
        row.update(status="stopped")
        self.assertEqual(pilot.event(row, {}, {}), dict(ms=3780000, eligible=False))


if __name__ == "__main__":
    unittest.main()
