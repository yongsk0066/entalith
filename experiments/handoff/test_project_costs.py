"""Negative controls on synthetic traces. These clocks do not enter a measurement."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_costs import ORDERS, canonical, digest, reference, savings, study, validate, workload


class Costs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases, controls = reference()
        cls.data = [dict(study(), os="Linux", arch="x86_64", python="synthetic")]
        for i, order in enumerate(ORDERS, 1):
            for arm in order:
                entries = [dict(record=r, start=10*j, end=10*j+9)
                           for j, r in enumerate(workload(cases, controls, arm))]
                cls.data.append(dict(arm=arm, round=i, events=entries, child_cpu_us=1, child_maxrss=1024))

    def score(self, data, **selection):
        return validate((canonical(dict(row, id=digest(canonical(row)))) for row in data), **selection)

    def test_past_inventory(self):
        data = copy.deepcopy(self.data)
        pin = "1"*64
        data[0]["host"] = pin
        with self.assertRaises(AssertionError):
            self.score(data)
        self.assertEqual(self.score(self.data), self.score(data, inventory=pin))
        for value in ("", "x"*64, "0"*64):
            with self.assertRaises(AssertionError):
                self.score(data, inventory=value)
        data[0]["review"] = pin
        with self.assertRaises(AssertionError):
            self.score(data, inventory=pin)

    def test_partition(self):
        totals = self.score(self.data)
        self.assertEqual(totals["A"][0]["total"], 189)
        self.assertEqual(totals["B"][2]["cold"], 18)
        self.assertEqual(totals["C"][3]["gap"], 20)
        self.assertEqual(totals["A"][1]["mib"], 1)
        self.assertEqual([sum(r["step"] == "audit" for r in workload(*reference(), arm))
                          for arm in "ABC"], [6, 6, 6])

    def test_order_and_refusal(self):
        for mutation in ("swapped", "missing", "receipt", "prior", "overlap", "refusal"):
            data = copy.deepcopy(self.data)
            events = data[3]["events"]
            stale, = [e["record"] for e in events if e["record"].get("edit") == "stale"]
            self.assertEqual(stale["code"], 1)
            self.assertEqual(stale["work"]["recipes"], ["Pulse.tick"])
            if mutation == "swapped":
                data[1], data[2] = data[2], data[1]
            elif mutation == "missing":
                data.pop()
            elif mutation == "receipt":
                events.pop()
            elif mutation == "prior":
                stale["work"]["recipes"].append("Board.reading")
            elif mutation == "overlap":
                events[1]["start"] = 8
            else:
                stale["code"] = 0
            with self.subTest(mutation=mutation), self.assertRaises((AssertionError, ValueError)):
                self.score(data)

    def test_decision(self):
        base = [{"total": 10}] * 6
        for trial, expected in (([9]*5 + [11], True), ([9]*5 + [15], False), ([5]*4 + [11]*2, False)):
            self.assertEqual(savings(base, [{"total": n} for n in trial])[2], expected)


if __name__ == "__main__":
    unittest.main()
