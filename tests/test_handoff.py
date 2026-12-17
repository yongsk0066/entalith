"""Check attribution independently of kernel decisions and saved preview IDs."""
from __future__ import annotations

import argparse
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT), str(ROOT / "tests")]
from evidence import Packet, Submission, pack, run
from goals import Goal, canonical
from observation_oracle import bits, outcomes, project, worlds
from repair.affine import Problem
from repair.correspondence import correspondence, coverage, obligation
from repair.diagnosis import dependencies, omit
from replay import Review, Workspace, digest, installation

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

    def test_refresh_removes_whole_lines(self):
        source = (ROOT / "contracts/parity.ent").read_bytes()
        current = ROOT / "goals/parity.json"
        previous = json.loads(current.read_bytes())
        previous["branches"][0].update(equations=["11"]*3, rhs="111")
        row = b"  equation 11 = 1;\n"
        comment = b"\t-- Keep the recorded order.\n\n"
        for newline in (b"\n", b"\r\n"):
            with self.subTest(newline=newline), tempfile.TemporaryDirectory() as tmp:
                base, goal, out = [Path(tmp) / f for f in ("base.ent", "old.json", "now.ent")]
                expected = source.replace(row, row + comment)
                raw = source.replace(row, row*2 + comment + b"\tequation 11 = 1; \t\n")
                raw = raw.replace(b"mix 1;", b"mix 100;")
                if newline == b"\r\n":
                    raw = raw.rstrip(b"\n").replace(b"\n", newline)
                    expected = expected.rstrip(b"\n").replace(b"\n", newline)
                base.write_bytes(raw)
                goal.write_bytes(canonical(previous))
                reply = subprocess.run([ROOT / "bin/entalith-repair", base, "--prepared", PREPARED,
                                        "--refresh", "--previous-expect", goal, "--expect", current,
                                        "--review", "--out", out], input=b"1\n", capture_output=True, timeout=120)
                self.assertEqual(reply.returncode, 0, (reply.stderr, reply.stdout[:240]))
                self.assertEqual(base.read_bytes(), raw)
                self.assertEqual(out.read_bytes(), expected)

    def test_each_observation_row(self):
        # Keep epoch, reader and answer fixed. Compute the result before
        # asking the CLI to choose a proof or a pair.
        groups = {False: [], True: []}
        stale = []
        for domain, necessary in (("join", range(8)), ("registry", range(4, 7))):
            old = APP / f"submissions/{domain}-ent-base/proof.ent"
            prior = APP / domain / "base/goal.json"
            saved = old.read_bytes()
            base = json.loads(prior.read_bytes())
            branch, = base["branches"]
            problem = Problem(branch, base["answer"], "observation", None)
            equations = list(zip(branch["equations"], branch["rhs"], strict=True))
            for index, row in enumerate(equations):
                required = {bit for bit in range(len(base["answer"])) if omit(problem, bit, index)["necessary"]}
                self.assertEqual(bool(required), index in necessary)
                for copies in (0, 2):
                    rows = equations[:index] + [row]*copies + equations[index+1:]
                    changed = dict(branch, equations=[m for m, _ in rows], rhs="".join(b for _, b in rows))
                    data = dict(base, branches=[changed])
                    possible = set(outcomes(data))
                    self.assertIn(base["answer"], possible)
                    lost = {i for reading in possible for i, b in enumerate(reading) if b != base["answer"][i]}
                    self.assertEqual(lost, set() if copies else required)
                    current = Goal.from_file(canonical(data))
                    stale.append(Submission(current, saved.decode("ascii")))
                    with tempfile.TemporaryDirectory() as folder:
                        goal, ent, pair = [Path(folder) / name for name in ("now.json", "now.ent", "pair.json")]
                        goal.write_bytes(canonical(data))
                        cli = [ROOT / "bin/entalith-repair", old, "--prepared", PREPARED, "--refresh",
                               "--previous-expect", prior, "--expect", goal, "--review",
                               "--out", ent, "--counterexample", pair]
                        reply = subprocess.run(cli, input=b"1\n", capture_output=True, timeout=120)
                        self.assertEqual(reply.returncode, 0, (domain, index, copies, reply.stderr))
                        self.assertEqual((ent.exists(), pair.exists()), (not lost, bool(lost)))
                        self.assertEqual(old.read_bytes(), saved)
                        if ent.exists():
                            self.assertNotRegex(ent.read_bytes(), rb"(?m)[ \t]+\r?$")
                        question = current.assess("conflict") if lost else current
                        groups[bool(lost)].append(Submission(question, (pair if lost else ent).read_text("ascii")))

        self.assertEqual([len(groups[k]) for k in (False, True)], [19, 11])
        review = Review.load()
        prefix = installation(None, review)
        with tempfile.TemporaryDirectory() as folder:
            ws = Workspace(review, Path(folder), installed=prefix)
            for item, answer in zip(stale, run(ws, stale), strict=True):
                self.assertEqual((answer["status"], answer["approved"]), ("REJECTED", False))
                self.assertEqual(answer["source_sha256"], digest(item.source.encode("ascii")))
                self.assertEqual(answer["goal_sha256"], item.goal.identity)
            packets = []
            for group in groups.values():
                issued = run(ws, group)
                packets.append([Packet.read(review, s.goal, pack(s, r), source=s.source)
                                for s, r in zip(group, issued, strict=True)])
        with tempfile.TemporaryDirectory() as folder:
            ws = Workspace(review, Path(folder), installed=prefix)
            for group in packets:
                replies = run(ws, [p.item for p in group])
                for packet, report in zip(group, replies, strict=True):
                    self.assertEqual(packet.compare(report)["status"], "AUDITED")
        print("30 stale refusals, 19 repairs and 11 conflicts audited")

    def test_coverage(self):
        # Compare affine ranks with the set of all odd XOR combinations.
        for masks, rhs in product(product(bits(2), repeat=2), bits(2)):
            branch = dict(inputs=2, id=7, equations=masks, rhs=rhs, project=["10", "01"],
                          offset="00", observe=["01"], bias="0")
            allowed = {x for x, _, _ in worlds(branch)}
            for n in range(1, len(allowed) + 1):
                for subset in combinations(sorted(allowed), n):
                    span = set(subset)
                    for a, b, c in combinations(subset, 3):
                        span.add(format(int(a, 2) ^ int(b, 2) ^ int(c, 2), "02b"))
                    for words in (subset, (*subset, subset[0])):
                        stats = coverage(branch, words)
                        self.assertEqual(1 << stats["selected_dimension"], len(span))
                        self.assertEqual(1 << stats["current_dimension"], len(allowed))
                        self.assertEqual(stats["spans_current"], span == allowed)
                        self.assertIn(stats["outside_span"], allowed - span if allowed != span else {None})

    def test_point_reduction(self):
        # The current source permits 01 and 10. Compare all two-bit affine
        # maps with an independent evaluation of every feasible selector.
        branch = dict(id=0, inputs=2, equations=["11"], rhs="1",
                      project=["10"], offset="0", observe=["0"], bias="0")
        current = Goal(dict(format="entalith.observation/1", epoch=2, branches=[branch], answer="0"))
        for a, b, z in product(bits(2), repeat=3):
            mapping = dict(columns=[a, b], shift=z)
            points = [(x, project(mapping["columns"], z, x)) for x in bits(2)]
            for subset, ok in ((points[1:3], True), (points, False),
                               ([points[1], points[2], ("01", "0" + points[1][1][1])],
                                points[1][1][0] == "0")):
                goal = obligation(current, mapping, subset).goal.description
                self.assertEqual(set(outcomes(goal)) == {goal["answer"]}, ok)
        with self.assertRaisesRegex(ValueError, "1..32"):
            obligation(current, mapping, [points[1]] * 33)
        with self.assertRaisesRegex(ValueError, "width"):
            obligation(current, mapping, [("0", "01")])

    def test_pair_block_boundaries(self):
        # The feasible words have leading zero. Exercise both an incomplete
        # last projection and the last constraint in a separate block.
        def case(width, rows, images):
            unit = ["0"*i + "1" + "0"*(width-i-1) for i in range(width)]
            branch = dict(id=0, inputs=width, equations=["0"*width]*(rows-1) + [unit[0]],
                          rhs="0"*rows, project=[unit[0]], offset="0", observe=["0"], bias="0")
            goal = Goal.from_file(canonical(dict(format="entalith.observation/1", epoch=2,
                                                 branches=[branch], answer="0")))
            matrix = [unit[i % width] for i in range(images)]
            shift = "0"*(images-1) + "1"
            mapping = dict(columns=matrix, shift=shift)
            words = ["0"*width, unit[-1], unit[1], unit[0]]
            return goal, mapping, [(x, project(matrix, shift, x)) for x in words]

        for dims in ((13, 7, 14), (15, 3, 5)):
            goal, mapping, points = case(*dims)
            x, y = points[2]
            wrong = (x, y[:-1] + str(1-int(y[-1])))
            for last, valid in ((points[2], True), (wrong, False), (points[3], False)):
                test = obligation(goal, mapping, [*points[:2], last]).goal.description
                self.assertEqual(len(test["branches"]), 8)
                self.assertEqual(set(outcomes(test)) == {test["answer"]}, valid)
            full = obligation(goal, mapping, [points[0]]*31 + [points[1]]).goal.description
            self.assertTrue(all(b["inputs"] == 32 for b in full["branches"]))
        for dims, reason in (((15, 4, 5), "branches"), ((9, 16, 32), "normalized records"),
                             ((16, 1, 1), "16-bit projection")):
            with self.assertRaisesRegex(ValueError, reason):
                obligation(*case(*dims))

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

    def test_joint_map(self):
        old = APP / "submissions/registry-ent-base/proof.ent"
        before, after = (APP / "registry" / step / "goal.json" for step in ("base", "one"))
        goals = ["--previous-expect", before, "--expect", after]
        x, y, z = "01000010", "01001010", "01010010"
        select = ["--map-input", x, z, "--map-input", y, x]

        def call(*cmd, code):
            result = subprocess.run([*cmd, "--json"], capture_output=True, timeout=300)
            self.assertEqual(result.returncode, code, (result.stdout[-400:], result.stderr[-400:]))
            reply = json.loads(result.stdout)
            self.assertEqual(reply["code"], code)
            self.assertIs(reply["approved"], cmd[0].name == "entalith" and code == 0)
            return reply

        with tempfile.TemporaryDirectory() as tmp:
            output, packet = Path(tmp) / "map.json", Path(tmp) / "new.vproof"
            cmd = [ROOT / "bin/entalith-repair", old, "--prepared", PREPARED, "--refresh", *goals]
            call(*cmd, *select, code=3)
            for extra in (["--map-input", x, x], ["--map-input", x, "1"], ["--map-input", z, x]):
                reply = call(*cmd, "--transport", output, *select, *extra, code=2)
                self.assertTrue(reply["unavailable"])
                self.assertFalse(reply["proposals"] or reply["attachments"] or output.exists())
            offered = call(*cmd, "--transport", output, *select, code=0)
            self.assertEqual(offered["written"], "preserve")
            self.assertEqual(offered["requested_pairs"], [dict(current=x, earlier=z), dict(current=y, earlier=x)])
            mapping = json.loads(output.read_bytes())
            before_goal, after_goal = [Goal.from_file(path.read_bytes()) for path in (before, after)]
            for points in [[(x, x)], [(z, z)], [(x, y)]]:
                checks, info = correspondence(before_goal, after_goal, mapping, points)
                self.assertFalse(checks[0]["matches"])
                self.assertIsNone(info)
            call(ROOT / "bin/entalith", "verify", output, *goals, "--claim", "preserve", "--bundle", packet, code=0)
            inspect = [ROOT / "bin/entalith-explain", packet, *goals, "--previous", old]
            result = call(*inspect, *select, "--prove-pairs", code=0)
            self.assertTrue(result["coverage"]["spans_current"])
            proof = result["point_proof"]
            self.assertEqual(proof["status"], "ACCEPTED")
            self.assertEqual(proof["source_sha256"], digest(proof["source"].encode("ascii")))
            self.assertEqual(proof["goal_sha256"], Goal(proof["question"]).identity)
            context = dict(review_sha256=result["review_sha256"], policy=result["policy"],
                           current_question_sha256=after_goal.identity, previous_question_sha256=before_goal.identity,
                           previous_source_sha256=digest(old.read_bytes()), transport_source_sha256=digest(output.read_bytes()),
                           transport_bundle_sha256=digest(packet.read_bytes()), pairs=offered["requested_pairs"])
            self.assertEqual(proof["context"], context)
            direct = call(inspect[0], output, *inspect[2:], *select, "--prove-pairs", code=0)
            self.assertEqual(direct["point_proof"], dict(proof, context=dict(context, transport_bundle_sha256=None)))
            self.assertEqual([row["image"] for row in result["checks"]], [z, x])
            wrong = call(*inspect, *select, "--map-input", y, z, "--prove-pairs", code=1)
            self.assertEqual(wrong["point_proof"]["status"], "REJECTED")
            self.assertEqual(wrong["point_proof"]["context"],
                             dict(context, pairs=[*context["pairs"], dict(current=y, earlier=z)]))
            self.assertEqual(wrong["status"], "MISATTRIBUTED")
            self.assertEqual(result["transport"], wrong["transport"])
            self.assertEqual(wrong["transport"]["status"], "AUDITED")
            self.assertIsNone(wrong["coverage"])
            other = Path(tmp) / "other.ent"
            other.write_bytes(old.read_bytes() + b"\n")
            invalid = call(*inspect[:-1], other, *select, code=3)
            self.assertIn("different earlier proof", invalid["reason"])
            self.assertEqual(invalid["status"], "UNRESOLVED")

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
            args = SimpleNamespace(previous=old, map_input=[], prove_pairs=False, evidence=ROOT / "contracts/changes/join-conflict.json",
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
