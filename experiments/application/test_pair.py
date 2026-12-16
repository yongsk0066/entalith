"""Compare the counterexample reader with a two-bit truth table."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pair import Goal, compare


def case(project):
    return Goal(dict(format="entalith.observation/1", epoch=4, answer="0", branches=[
        dict(id=5, inputs=2, equations=["11"], rhs="1", project=[project],
             offset="1", observe=["1"], bias="0")]))


class Counterexamples(unittest.TestCase):
    def test_pairs(self):
        for project in ("11", "10", "00"):
            goal = case(project)
            for a, b in product(("00", "01", "10", "11"), repeat=2):
                pair = dict(left=dict(id=5, bits=a), right=dict(id=5, bits=b))
                if project == "10" and {a, b} == {"01", "10"}:
                    self.assertEqual(compare(goal, pair), (a[1], b[1]))
                else:
                    with self.assertRaises(ValueError):
                        compare(goal, pair)

    def test_shape(self):
        for wrong in (None, {}, dict(id=5, bits=10), dict(id=6, bits="10"),
                      dict(id=5, bits="0x"), dict(id=5, bits="001"), dict(id=True, bits="10"),
                      dict(id=5, bits="10", claim="1")):
            with self.assertRaises(ValueError):
                compare(case("10"), dict(left=wrong, right=dict(id=5, bits="01")))


if __name__ == "__main__":
    unittest.main()
