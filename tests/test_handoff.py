"""Check attribution independently of kernel decisions and saved preview IDs."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT), str(ROOT / "tests")]
from goals import Goal, canonical
from observation_oracle import bits, worlds
from repair.affine import Problem
from repair.diagnosis import dependencies, omit
from replay import digest

APP = ROOT / "experiments/application"
TRIAL = ROOT / "experiments/maintenance"
PREPARED = None


class Handoff(unittest.TestCase):
    def test_omit(self):
        # Exhaust consistent two-column, three-row observations, including
        # duplicate equations and both constant and nonconstant readings.
        count = 0
        for masks in product(bits(2), repeat=3):
            for rhs, read in product(bits(3), bits(2)):
                b = dict(inputs=2, id=7, equations=masks, rhs=rhs, project=["10", "01"],
                         offset="10", observe=[read], bias="1")
                outputs = {value for _, _, value in worlds(b)}
                if len(outputs) != 1:
                    continue
                problem = Problem(b, next(iter(outputs)), "observation", None)
                factors = [m for m in bits(3) if problem.factor(0, m)]
                self.assertTrue(factors)
                for j in range(3):
                    kept = dict(b, equations=masks[:j]+masks[j+1:], rhs=rhs[:j]+rhs[j+1:])
                    possible = {value for _, _, value in worlds(kept)}
                    test = omit(problem, 0, j)
                    needed = test["necessary"]
                    self.assertEqual(needed, len(possible) == 2)
                    self.assertEqual(needed, all(m[j] == "1" for m in factors))
                    if needed:
                        self.assertEqual(set(test["readings"]), possible)
                    else:
                        self.assertIn(test["bypass"], factors)
                        self.assertEqual(test["bypass"][j], "0")
                    count += 1
        print(count, "single-occurrence deletions compared with exhaustive worlds and factors")

    def test_duplicate(self):
        prior = dict(inputs=2, id=7, equations=["10", "10", "01"], rhs="000",
                     project=["10", "01"], offset="00", observe=["01"], bias="0")
        current = dict(prior, equations=["00"], rhs="0")
        samples = [dict(branch=7, input=w, reading=w[1]) for w in ("00", "11")]
        for mix, support in (("111", [0, 1, 2]), ("001", [2])):
            info, = dependencies(prior, current, "0", [mix], samples)
            self.assertEqual(info["required"], [2])
            self.assertEqual(info["separating"], [0, 1, 2])
            self.assertEqual(info["previous_rows"], support)
        with self.assertRaisesRegex(ValueError, "combination"):
            dependencies(prior, current, "0", ["010"], samples)
        samples[0]["reading"] = "1"
        with self.assertRaisesRegex(ValueError, "sample"):
            dependencies(prior, current, "0", ["001"], samples)

    def test_selection(self):
        old = APP / "join/base/goal.json"
        previous = APP / "submissions/join-ent-base/proof.ent"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            proof = folder / "source.ent"
            raw = previous.read_bytes().replace(b"\n", b"\r\n").rstrip()
            proof.write_bytes(raw)
            goal, out = folder / "now.json", folder / "new.ent"
            args = [ROOT / "bin/entalith-repair", proof, "--expect", goal, "--previous-expect", old,
                    "--prepared", PREPARED, "--refresh"]
            def invoke(code, *opts, choice=""):
                reply = subprocess.run([*args, *opts], text=True, input=choice,
                                       capture_output=True, timeout=60)
                self.assertEqual(reply.returncode, code, reply.stderr + reply.stdout[:200])
                self.assertEqual(proof.read_bytes(), raw)
                return reply.stdout
            before = json.loads(old.read_bytes())
            for switch in (dict(answer="0000"), dict(branches=[dict(before["branches"][0], id=5)]),
                           dict(branches=[dict(before["branches"][0], bias="1000")])):
                goal.write_bytes(canonical(dict(before, **switch)))
                self.assertIn("intent", invoke(3, "--json"))
            goal.write_bytes(canonical(dict(before, epoch=902)))
            options = ["--review", "--out", out]
            self.assertIn("Cancelled", invoke(2, *options, choice="\n"))
            invoke(3, *options, choice="3\n")
            self.assertFalse(out.exists())
            invoke(0, *options, choice="1\n")
            self.assertEqual(out.read_bytes(), raw.replace(b"at 801", b"at 902"))
            invoke(3, *options, choice="1\n")
            # Duplicate a row. Observe equal values and preserve the earlier layout.
            original, = before["branches"]
            extra = dict(original, equations=original["equations"] + original["equations"][:1],
                         rhs=original["rhs"] + original["rhs"][:1])
            goal.write_bytes(canonical(dict(before, branches=[extra])))
            out.unlink()
            invoke(0, *options, choice="1\n")
            self.assertEqual(out.read_bytes().count(b"equation "), 9)
            self.assertEqual(out.read_bytes().replace(b"\r\n", b"").count(b"\n"), 0)
            out.unlink()
            # A saved question change while the user reads a diff expires this offer.
            with subprocess.Popen([*args, *options], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, stderr=subprocess.PIPE) as pending:
                self.assertIn("Advisory only", pending.stdout.readline())
                goal.write_bytes(canonical(before))
                reply, error = pending.communicate("1\n", timeout=60)
                self.assertEqual(pending.returncode, 3, error + reply)
                self.assertIn("changed during selection", reply)
            self.assertFalse(out.exists())
            goal.write_bytes((APP / "join/two/goal.json").read_bytes())
            evidence = folder / "conflict.json"
            invoke(0, "--review", "--counterexample", evidence, choice="1\n")
            self.assertEqual(json.loads(evidence.read_bytes())["kind"], "conflict")
            retained = evidence.read_bytes()
            evidence.unlink()
            # Review once, before knowing which kind of evidence is possible.
            both = [*options, "--counterexample", evidence]
            self.assertIn(f"Wrote {evidence}.", invoke(0, *both, choice="1\n"))
            self.assertFalse(out.exists())
            self.assertEqual(evidence.read_bytes(), retained)
            evidence.unlink()
            goal.write_bytes((APP / "join/one/goal.json").read_bytes())
            self.assertIn(f"Wrote {out}.", invoke(0, *both, choice="1\n"))
            self.assertFalse(evidence.exists())
            self.assertIn(b"at 802", out.read_bytes())
            out.unlink()
            invoke(3, *options, "--transport", evidence, choice="1\n")
            self.assertFalse(out.exists() or evidence.exists())

    def test_explanation_rechecks_both_inputs(self):
        from runpy import run_path
        from types import SimpleNamespace
        from unittest.mock import patch
        from replay import ReviewError
        explain = run_path(str(ROOT / "bin/entalith-explain"))["explain"]
        attribute = explain.__globals__["attribute"]
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "base.ent"
            raw = (APP / "submissions/join-ent-base/proof.ent").read_bytes()
            old.write_bytes(raw)
            args = SimpleNamespace(previous=old, conflict=ROOT / "contracts/changes/join-conflict.json",
                                   previous_expect=APP / "join/base/goal.json", expect=APP / "join/two/goal.json",
                                   lean_prefix=None, check=[("2", "6", "cause")])

            def edited(*values):
                # Replace the earlier source with identical bytes during the second check.
                old.unlink()
                old.write_bytes(raw)
                return attribute(*values)

            with patch.dict(explain.__globals__, attribute=edited):
                with self.assertRaisesRegex(ReviewError, "explanation inputs"):
                    explain(args)

    def test_conflict_attribution(self):
        # Reuse the exact two *submitted* points, even when search would
        # choose another pair. Only the accompanying explanation changes.
        for region, step, expected in (("north", "y", 6), ("south", "x", 5)):
            data = TRIAL / region / "literal"
            earlier = TRIAL / "submissions" / region / "literal/GE"
            current = data / step / "goal.json"
            goal = Goal.from_file(current.read_bytes())
            points = json.loads((earlier / (step + ".json")).read_bytes())
            branch, = goal.description["branches"]
            table = {word: value for word, _, value in worlds(branch)}
            samples = [dict(branch=point["id"], input=point["bits"], reading=table[point["bits"]])
                       for point in (points["left"], points["right"])]
            bit = next(i for i, (a, b) in enumerate(zip(*(s["reading"] for s in samples), strict=True)) if a != b)
            with tempfile.TemporaryDirectory() as tmp:
                evidence = Path(tmp) / "pair.json"
                evidence.write_bytes(canonical(dict(format="entalith.obstruction/1", kind="conflict",
                                                    goal_sha256=goal.identity, samples=samples)))
                command = [ROOT / "bin/entalith-explain", evidence, "--previous", earlier / "base.ent",
                           "--previous-expect", data / "base/goal.json", "--expect", current, "--json"]
                for blame in (expected, 0):
                    call = subprocess.run([*command, "--check", str(bit), str(blame), "cause",
                                           "--check", str(bit), "0", "first"], capture_output=True, timeout=180)
                    self.assertEqual(call.returncode, int(blame != expected), call.stdout[:850])
                    result = json.loads(call.stdout)
                    self.assertFalse(result["approved"])
                    self.assertEqual(result["conflict"]["source_sha256"], digest(evidence.read_bytes()))
                    self.assertEqual(result["conflict"]["status"], "ACCEPTED")
                    self.assertEqual([test["matches"] for test in result["checks"]], [blame == expected, True])
                    self.assertEqual(result["pair"], samples)
                    if blame == expected:
                        good = result
                    else:
                        for key in ("previous", "conflict", "diagnosis"):
                            self.assertEqual(good[key], result[key])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepared", type=Path, required=True)
    opts, rest = parser.parse_known_args()
    PREPARED = opts.prepared.resolve()
    unittest.main(argv=sys.argv[:1]+rest, verbosity=2)
