"""Exercise the optional repair service against independent inputs, counts and replay."""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT), str(ROOT / "tests")]
from contract_cases import contract, image_bytes
from evidence import Submission, run
from experiments.repair.check import compare_proposals
from experiments.sampling import fixtures as samples
from frontend import Analyzer, Prepared
from goals import Goal
from observation_oracle import heterogeneous, outcomes, pairs, tiny, unsolved
from repair import affine
from repair.service import preview
from repair.surface import Draft, Edit, apply
from replay import Review, ReviewError, Workspace, digest, installation
from server.submission import Runner, Selection

PREPARED = None


def domains():
    for _, goal, _, truth, _ in tiny(observed=True):
        yield "one", goal, truth
    for goal, _, truth, _ in pairs():
        yield "two", goal, truth
    for goal in heterogeneous():
        yield "mixed", goal, set(outcomes(goal)) == {goal["answer"]}


class Repairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = Review.load()
        cls.prefix = installation(None, cls.review)
        cls.prepared = Prepared.load(cls.review, PREPARED, cls.prefix)
        cls.runner = Runner(cls.review, cls.prefix, None)
        cls.offers = []

    @classmethod
    def tearDownClass(cls):
        if cls.offers:
            compare_proposals(cls.offers)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="repair checks ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "saved file.ent"
        self.goal = self.folder / "independent.json"
        self.image = self.folder / "program.wasm"

    def capture(self, text, expect, image=None):
        self.source.write_bytes(text.encode())
        if type(expect) is dict:
            self.goal.write_text(json.dumps(expect))
            expect = str(self.goal)
        elif expect not in self.review.challenges:
            expect = str(ROOT / f"goals/{expect}.json")
        if image is not None:
            self.image.write_bytes(image)
        sel = Selection("repair", self.source, expect, self.image if image is not None else None, None)
        return self.runner.capture(sel, text)

    def exercise(self, action):
        async def session():
            analyzer = Analyzer(self.prepared)
            try:
                async def offer(text, expect="reader17", *, generate=False, image=None):
                    data = self.capture(text, expect, image)
                    result = await preview(analyzer, self.runner, data, generate=generate)
                    self.assertEqual(self.source.read_bytes(), text.encode())
                    self.assertFalse(result.describe()["approved"])
                    self.assertFalse(list(self.folder.glob("*.vproof")))
                    self.assertTrue(self.runner.matches(data, text))
                    self.offers.extend((text, p) for p in result.proposals)
                    return result
                return await action(offer)
            finally:
                await analyzer.close()
        return asyncio.run(session())

    def replay(self, items):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(self.review, Path(tmp), installed=self.prefix)
            for i in range(0, len(items), 32):
                subset = items[i:i + 32]
                for item, r in zip(subset, run(ws, subset), strict=True):
                    self.assertEqual(r["status"], "ACCEPTED", r.get("reason"))
                    self.assertEqual(r["goal_sha256"], item.goal.identity)
                    self.assertTrue(r["approved"])
                    self.assertEqual(r["source_sha256"], digest(item.source.encode()))

    def test_finite_oracle(self):
        async def check(offer):
            counts, items = {}, []
            for domain, goal, truth in domains():
                text = unsolved(goal)
                report = await offer(text, goal, generate=True)
                self.assertEqual(len(report.proposals), int(truth), (domain, goal, report.notes))
                entry = counts.setdefault(domain, [0, 0])
                entry[int(truth)] += 1
                for p in report.proposals:
                    self.assertEqual(p.draft.route, "certificate")
                    items.append(Submission(Goal(goal), p.text))
            self.assertEqual(counts, {"one": [84, 44], "two": [104, 24], "mixed": [0, 32]})
            return items
        self.replay(self.exercise(check))

    def test_reviewed_rules_and_spans(self):
        async def check(offer):
            items = []
            pause = contract("paused")
            for end, separator, tab in product(("\n", ""), ("\n", "\r\n"), ("\t", "")):
                text = (pause.replace("claim a ", "claim branchB ").replace("parts, a);", "parts , branchB  );")
                        .replace("compose answer", tab + "compose answer").rstrip("\n") + end).replace("\n", separator)
                result = await offer(text)
                self.assertEqual([p.draft.route for p in result.proposals], ["join", "exclude"])
                join, direct = result.proposals
                expected = (text.replace("compose answer", "claim branchB1 using right;" + separator +
                                         tab + "compose answer").replace("branchB  );", "branchB, branchB1  );"))
                self.assertEqual(join.text, expected)
                self.assertIn("lift(seen, real);", direct.text)
                self.assertIn("-- B was suspended before a usable summary arrived." + separator, direct.text)
                self.assertNotIn("using left;", direct.text)
                for p in result.proposals:
                    self.assertNotIn("byHand", p.text)
                    self.assertEqual(p.text.endswith("\n"), bool(end))
                    items.append(Submission(result.goal, p.text))
            stale = await offer(contract("stale"))
            self.assertEqual(stale.proposals[0].text, contract("covered"))
            blank = contract("covered").replace("join(seen, real, all, parts, a, b)", "join")
            empty = "\n".join(x for x in blank.splitlines() if not x.startswith("claim "))
            all_missing = await offer(empty)
            self.assertEqual(len(all_missing.describe()["slots"]), 6)
            self.assertEqual(len(all_missing.proposals), 2)
            items.extend(Submission(all_missing.goal, p.text) for p in all_missing.proposals)
            # One earlier proof occupies two positions. Fill the gap without a duplicate claim.
            repeated = contract("repeat").replace("compose(call, stable, call)", "compose(call, stable)")
            self.assertFalse((await offer(repeated, "repeat")).proposals)
            image = image_bytes(self.review)
            filled = await offer(repeated, "repeat", image=image)
            self.assertEqual(filled.proposals[0].text, contract("repeat"))
            items.append(Submission(filled.goal, filled.proposals[0].text, image))
            bad = await offer(repeated, "repeat", image=image + b"\x00")
            self.assertFalse(bad.proposals)
            self.assertIn("artifact differs", " ".join(bad.notes))
            return items
        self.replay(self.exercise(check))

    def test_affine_repairs(self):
        async def check(offer):
            items = []
            specimen = contract("family")
            for pattern, bad in (("witness 1000;", "witness 0000;"), ("mix 01;", "mix 10;"),
                                 ("witness 011;", "witness 111;")):
                text = specimen.replace(pattern, bad, 1)
                with patch("repair.producer.solve", side_effect=AssertionError("generation was not requested")):
                    plain = await offer(text, "telemetry")
                    self.assertFalse(plain.proposals)
                fixed = await offer(text, "telemetry", generate=True)
                p, = fixed.proposals
                self.assertEqual(len(p.draft.edits), 1)
                if "011" not in pattern:
                    self.assertIn("witness 011;", p.text)  # noncanonical but valid
                items.append(Submission(fixed.goal, p.text))
            bad_gate = contract("gate").replace("mix 11;", "mix 01;")
            gate = await offer(bad_gate, "gate", generate=True)
            self.assertEqual(gate.proposals[0].text, contract("gate"))
            items.append(Submission(gate.goal, gate.proposals[0].text))
            first = specimen[specimen.index("certificate pair"):specimen.index("certificate single")]
            gap = specimen.replace(first, "").replace("single", "evidence")
            result = await offer(gap, "telemetry", generate=True)
            p, = result.proposals
            self.assertIn("certificate evidence1 for boardA", p.text)
            self.assertIn("witness 011;", p.text)
            items.append(Submission(result.goal, p.text))
            for source in (specimen, specimen.replace("at 42", "at 43"),
                           specimen.replace("inputs 4", "inputs 5"), specimen.replace("gives 11", "gives 01")):
                refused = await offer(source, "telemetry", generate=True)
                self.assertFalse(refused.proposals)
                self.assertTrue(refused.notes)
            return items
        self.replay(self.exercise(check))

    def test_explicit_suffix_and_protected_steps(self):
        async def check(offer):
            rec = contract("recovery")
            head = rec[:rec.index("certificate r")]
            steps = rec[rec.index("claim a"):rec.index("claim b")]
            text = head + steps + "-- keep the prefix\ncompose result using agree(left  );\nconclude result;\n"
            missing = await offer(text, "recovery", generate=True)
            p, = missing.proposals
            self.assertIn(steps + "-- keep the prefix\nclaim aligned using factor(evidence);", p.text)
            self.assertIn("agree(left, aligned  );", p.text)
            self.assertIn("claim aligned using factor(evidence);", p.draft.detail)
            self.assertIn("compose result using agree(left, aligned);", p.draft.detail)
            good = (await offer(p.text, "recovery")).source
            self.assertTrue(affine.preserves(missing.source, good))
            for old, new in (("gives 00", "gives 01"), ("keep", "drop"), ("claim a", "claim  a")):
                edited = (await offer(p.text.replace(old, new, 1), "recovery")).source
                self.assertFalse(affine.preserves(missing.source, edited))
            items = [Submission(missing.goal, p.text)]
            dangling = head + rec[rec.index("claim a"):]
            not_bound = await offer(dangling, "recovery", generate=True)
            self.assertFalse(not_bound.proposals)
            self.assertIn("Restore the referenced certificate r", " ".join(not_bound.notes))
            gate = contract("gate")
            for source in (rec, gate):
                root = source[source.index("compose "):].split("agree(")[0]
                empty = source[:source.index("certificate ")] + root + "agree;\n" + source.splitlines()[-1]
                result = await offer(empty, "gate" if source == gate else "recovery", generate=True)
                fixed, = result.proposals
                self.assertFalse(fixed.text.endswith("\n"))
                if source == gate:
                    self.assertIn("claim empty using contradiction(evidence1);", fixed.text)
                items.append(Submission(result.goal, fixed.text))
            prefix = (gate[:gate.index("certificate on")] +
                      gate[gate.index("certificate absent"):gate.index("claim actual")] +
                      gate[gate.index("claim empty"):].replace("agree(actual, empty)", "agree(empty)"))
            wrong = await offer(prefix, "gate", generate=True)
            self.assertFalse(wrong.proposals)
            self.assertIn("Match the earlier arguments", " ".join(wrong.notes))
            return items
        self.replay(self.exercise(check))

    def test_locations_and_counterexamples(self):
        from repair.producer import NoCertificate

        async def check(offer):
            original = contract("family")
            typo = original.replace("witness 011;", "witness 011; -- note")
            broken = await offer(typo, "telemetry")
            self.assertIn("25:16  unexpected character", broken.notes[0])
            for enabled in (False, True):
                wrong = await offer(original.replace("gives 11", "gives 01"), "telemetry", generate=enabled)
                self.assertFalse(wrong.proposals)
                note = " ".join(wrong.notes)
                for phrase in ("boardA at 19:41", "1000 projects to 11", "declares gives 01"):
                    self.assertIn(phrase, note)
            goal = json.loads((ROOT / "goals/telemetry.json").read_bytes())
            goal["answer"] = "0"
            source = unsolved(goal)
            refused = await offer(source, goal, generate=True)
            self.assertFalse(refused.proposals)
            self.assertIn("yields 1. The goal requires 0", " ".join(refused.notes))
            # Neither an invalid nor a conforming assignment explains a conflicting observation.
            for word, answer in [("not evidence", "0"), ("0000", "0"), ("1000", "1")]:
                goal["answer"] = answer
                with patch("repair.producer.solve", side_effect=NoCertificate(3, 0, word)):
                    reply = await offer(unsolved(goal), goal, generate=True)
                self.assertFalse(reply.proposals)
                self.assertIn("No certificate found", " ".join(reply.notes))
                self.assertNotIn("Feasible input", " ".join(reply.notes))
        self.exercise(check)

    def test_counterexample_assignments(self):
        from observation_oracle import bits, worlds
        from repair.producer import NoCertificate, solve
        # All pairs of equations on three bits, all linear projections and requested bits.
        empty = confirmed = counterexamples = 0
        for a, b, rhs, row, answer in product(bits(3), bits(3), bits(2), bits(3), bits(1)):
            branch = dict(id=1, inputs=3, equations=[a, b], rhs=rhs, project=[row], offset="0",
                          observe=["1"], bias="0")
            values = {word: value for word, _, value in worlds(branch)}
            try:
                word, _ = solve(branch, answer)
            except NoCertificate as exc:
                self.assertIn(exc.word, values)
                self.assertNotEqual(values[exc.word], answer)
                counterexamples += 1
            else:
                self.assertEqual(set(values.values()), {answer} if word else set())
                self.assertEqual(word is None, not values)
                empty += int(word is None)
                confirmed += int(word is not None)
        self.assertEqual((empty, confirmed, counterexamples), (720, 757, 2619))

    def test_dimension_boundaries(self):
        async def check(offer):
            items = []
            for count, width in [(1, 16), (8, 1)]:
                identity = [("0"*i + "1").ljust(width, "0") for i in range(width)]
                rows = [s.ljust(32, "0") for s in identity]
                expected = "1" * width
                branches = [dict(id=i, inputs=32, equations=rows, rhs=expected, project=rows,
                                 offset="0"*width, observe=identity, bias="0"*width) for i in range(count)]
                goal = dict(format="entalith.observation/1", epoch=4294967295, answer=expected, branches=branches)
                found = await offer(unsolved(goal), goal, generate=True)
                self.assertEqual(len(found.proposals), 1, found.notes)
                items.append(Submission(found.goal, found.proposals[0].text))
            return items
        self.replay(self.exercise(check))

    def test_schedule(self):
        image = samples.image()

        async def check(offer):
            items = []
            for name, expected in (("early", "reader"), ("directed", "loose")):
                good = samples.source(name)
                for kept, ending, generate in (("keep", "\n", False), ("keep 3", "\r\n", True),
                                               ("keep\t2 3", "\n", False), ("keep 2 2", "\n", False)):
                    before = good.replace("keep 2", kept).replace("\n", ending)
                    result = await offer(before, f"sampling/{expected}", image=image, generate=generate)
                    self.assertEqual(len(result.proposals), 1, (kept, result.notes))
                    proposal, = result.proposals
                    self.assertEqual(proposal.draft.route, "Repair the keep list")
                    self.assertEqual(len(proposal.draft.edits), 1)
                    self.assertEqual(proposal.text, good.replace("\n", ending))
                    items.append(Submission(result.goal, proposal.text, image))
            # The selected screen can prove an empty region. A later
            # reservation can consume a singleton surviving the edit.
            empty = samples.source("empty").replace("prune 1", "narrow 1").replace("head 1;\n}",
                                                                              "head 1 keep;\n}")
            tail = samples.source("early").replace(
                "keep 2;", "keep 2;\n  take 5 at 17 owner 9 head 2;\n"
                           "  witness 5 at 17 owner 9 head 2 returned 20;")
            for good, key in ((empty, "empty"), (tail, "reader")):
                wrong = good.replace("keep", "keep 3")
                result = await offer(wrong, f"sampling/{key}", image=image)
                proposal, = result.proposals
                self.assertEqual(proposal.text, good)
                items.append(Submission(result.goal, proposal.text, image))
            return items
        self.replay(self.exercise(check))

    def test_schedule_limits(self):
        image = samples.image()
        wrong = samples.source("early").replace("keep 2", "keep 3")
        loose = samples.source("loose").replace("keep 2 3", "keep 2")

        async def check(offer):
            for a, b in (("narrow 4", "narrow 3"), ("owner 9 head 2 keep", "owner 8 head 2 keep"),
                         ("head 2 keep", "head 1 keep"), ("narrow 4 at 17", "narrow 4 at 18"),
                         ("returned 20", "returned 22"), ("credits 6", "credits 3"),
                         ("keep 3;", "keep 3;\n  resume at 17;")):
                refused = await offer(wrong.replace(a, b), "sampling/reader", image=image)
                self.assertFalse(refused.proposals, (a, b))
            for text, expected in ((loose, "loose"), (wrong, "wide"), (samples.source("early"), "reader")):
                result = await offer(text, "sampling/" + expected, image=image)
                self.assertFalse(result.proposals, (text, expected))
                self.assertIn("No keep-list edit offered", " ".join(result.notes))
            with self.assertRaisesRegex(ReviewError, "goal SHA-256"):
                await offer(wrong, "sampling/reader", image=image[:-1])
            altered = json.loads((samples.GOALS / "reader.json").read_bytes())
            altered["image_sha256"] = digest(image[:-1])
            self.assertFalse((await offer(wrong, altered, image=image[:-1])).proposals)
            # Neither an unrelated equivalent source edit nor a change of route is a repair.
            for text in (samples.source("early") + "\n", samples.source("direct")):
                fake = Draft("broader rewrite", "test", (Edit(0, wrong, text),))
                with patch("repair.sampling.suggest", return_value=[fake]):
                    invalid = await offer(wrong, "sampling/reader", image=image)
                    self.assertFalse(invalid.proposals)
        self.exercise(check)

    def test_bad_producers_and_unsupported_inputs(self):
        async def check(offer):
            for candidate in [(None, ["11"]), ("000", ["11", "01"]), ("100", ["00", "01"]),
                              ("100", ["11"]), ("100", [0, 0]), ("100;\n}", ["11", "01"]), None]:
                with patch("repair.producer.solve", return_value=candidate):
                    bad = contract("recovery").replace("witness 100;", "witness 000;")
                    result = await offer(bad, "recovery", generate=True)
                    self.assertFalse(result.proposals, candidate)
                    self.assertIn("No complete certificate", " ".join(result.notes))
            for name, key in [("paused", "reader"), ("stale", "wide"), ("direct", "reader")]:
                result = await offer(samples.source(name), "sampling/" + key, image=samples.image(),
                                     generate=True)
                self.assertFalse(result.proposals)
                self.assertIn("schedule", " ".join(result.notes))
            pause = contract("paused")
            for text, goal in ((pause, "reader18"), (pause.replace("answer;", "other;"), "reader17"),
                               (pause.replace("GlobalBytes", "Left"), "reader17"),
                               (pause.replace("using left", "using"), "reader17"),
                               ((ROOT / "examples/paused.ent").read_text(), "reader17"),
                               (contract("conflict"), "reader18")):
                result = await offer(text, goal)
                self.assertFalse(result.proposals)
                self.assertTrue(result.notes)
        self.exercise(check)

    def test_changed_inputs(self):
        data = self.capture(contract("paused"), "reader17")
        self.source.write_bytes(b"-- stale\n")
        self.assertFalse(self.runner.matches(data, contract("paused")))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (*self.review.sources, "review/inputs.toml"):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / path).read_bytes())
            runner = Runner(Review.load(root), self.prefix, None)
            self.source.write_text(contract("paused"))
            for path in ("review/inputs.toml", "review/challenges.toml", "proofs/Reader.lean"):
                target = root / path
                original = target.read_bytes()
                captured = runner.capture(data.selection, contract("paused"))
                target.write_bytes(original + b"\n")
                self.assertFalse(runner.matches(captured, contract("paused")))
                with self.assertRaises(ReviewError):
                    runner.capture(data.selection, contract("paused"))
                tmpfile = root / "original"
                tmpfile.write_bytes(original)
                tmpfile.replace(target)
                self.assertFalse(runner.matches(captured, contract("paused")))

    def test_change_relations_and_refutations(self):
        from observation_oracle import worlds
        from repair.change import mapping, relation, transform
        from repair.obstruction import propose
        small = [g["branches"][0] for key, g, *_ in tiny(observed=True) if key[-1] == "0"]
        for a, b in product(small, repeat=2):
            before, after = [{w: v for w, _, v in worlds(branch)} for branch in (a, b)]
            x, y = set(before), set(after)
            overlap = x & y
            domain = ("equal" if x == y else "extension" if x < y else "restriction" if y < x
                      else "overlap" if overlap else "disjoint")
            reading = ("no common input" if not overlap else "equal" if all(
                before[w] == after[w] for w in overlap) else "differs")
            result = relation(a, b)
            self.assertEqual((result["domain"], result["reading"]), (domain, reading))
            self.assertEqual((result["previous_empty"], result["current_empty"]), (not x, not y))
        for _, g, _ in domains():
            samples = {(b["id"], w): v for b in g["branches"] for w, _, v in worlds(b)}
            values = set(samples.values())
            candidate = propose(Goal(g))
            if values == {g["answer"]}:
                self.assertIsNone(candidate)
            elif not values:
                self.assertEqual(candidate["kind"], "empty")
                self.assertEqual(len(candidate["contradictions"]), len(g["branches"]))
            else:
                self.assertEqual(candidate["kind"], "different" if len(values) == 1 else "conflict")
                read = set()
                for s in candidate["samples"]:
                    self.assertEqual(samples[s["branch"], s["input"]], s["reading"])
                    read.add(s["reading"])
                self.assertEqual(len(read), min(len(values), 2))
                self.assertTrue(read - {g["answer"]})
        a, b, c = ("10", "0"), ("01", "1"), ("10", "1")
        self.assertEqual(mapping([a, b, a], [a, a, b]), [0, 2, 1])
        for new in ([b, a], [b, a, c], [b, a, a, a]):
            pos = mapping([a, b, a], new)
            self.assertEqual(pos, [None, 0, None])
            self.assertIsNone(transform("001", pos, len(new)))
            self.assertEqual(transform("010", pos, len(new)), "1".ljust(len(new), "0"))
        # A matching coefficient mask alone cannot survive an RHS flip.
        branch = dict(small[0], equations=["1"], rhs="1", project=["1"], observe=["1"])
        self.assertFalse(affine.Problem(branch, "0", "new", None).factor(0, "1"))
        self.assertTrue(affine.Problem(dict(branch, offset="1"), "0", "new", None).factor(0, "1"))
        self.assertEqual(relation(branch, dict(branch, inputs=2))["domain"], "unknown")

    def test_trace_conflict(self):
        from observation_oracle import bits, project, worlds
        from repair.change import lost_premises
        # Two copies of u and one of v. All three occur in the old proof
        # of v. Two flips can cancel, while three do change the reading.
        old = dict(inputs=2, id=7, equations=["10", "10", "01"], rhs="000",
                   project=["10", "01"], offset="00", observe=["01", "11"], bias="00")
        mixes = ["111", "101"]
        self.assertTrue(all(affine.Problem(old, "00", "observation", None).checks("00", mixes)))
        counts = Counter()
        for mask, value, bias in product(bits(2), "01", bits(2)):
            new = dict(old, equations=[mask], rhs=value, bias=bias)
            points = [dict(branch=7, input=w, reading=v) for w, _, v in worlds(new)]
            for left, right in product(points, repeat=2):
                pair = [left, right]
                rows = [project(old["equations"], old["rhs"], x["input"]) for x in pair]
                expected = []
                for i, mix in enumerate(mixes):
                    if left["reading"][i] == right["reading"][i]:
                        continue
                    ids = [j for j, z in enumerate(mix) if z == "1" and rows[0][j] != rows[1][j]]
                    self.assertEqual(len(ids) % 2, 1)
                    self.assertTrue(all(old["equations"][j] not in ("00", mask) for j in ids))
                    expected.append(dict(bit=i, previous_rows=ids))
                    counts[len(ids)] += 1
                self.assertEqual(lost_premises(old, new, mixes, pair), expected)
        self.assertEqual(set(counts), {1, 3})
        # A changed reader can introduce a conflict without losing the
        # prior argument. The first bit is now u. Only trace the second.
        new = dict(old, equations=["00"], rhs="0", observe=["10", "11"])
        pair = [dict(branch=7, input=w, reading=w2) for w, w2 in (("00", "00"), ("10", "11"))]
        self.assertEqual(lost_premises(old, new, mixes, pair), [dict(bit=1, previous_rows=[0])])
        for change in (dict(id=1), dict(inputs=3), dict(observe=["01"])):
            self.assertEqual(lost_premises(old, new | change, mixes, pair), [])
        pair[1]["branch"] = 8
        self.assertEqual(lost_premises(old, new, mixes, pair), [])

    def test_carry_cli(self):
        app = ROOT / "experiments/application"
        items = []
        for domain, count, relation in (("join", 4, "equal"), ("registry", 3, "overlap")):
            previous = app / f"submissions/{domain}-ent-base/proof.ent"
            old_goal = app / domain / "base/goal.json"
            for change in ("one", "two"):
                goal = app / domain / change / "goal.json"
                current = Goal.from_file(goal.read_bytes())
                self.source.write_text(unsolved(current.description))
                args = [sys.executable, "-ISB", ROOT / "bin/entalith-repair", self.source,
                        "--prepared", PREPARED, "--json", "--expect", goal, "--previous", previous,
                        "--previous-expect", old_goal, "--generate"]

                def invoke(*extra, code=0):
                    r = subprocess.run([*args, *extra], capture_output=True, cwd=self.folder, timeout=90)
                    self.assertEqual(r.returncode, code, (r.stdout, r.stderr))
                    data = json.loads(r.stdout)
                    self.assertFalse(data["approved"])
                    return data

                if change == "two":
                    dest = self.folder / (domain + ".json")
                    reply = invoke("--counterexample", dest)
                    self.assertEqual(reply["written"], "conflict")
                    self.assertEqual(json.loads(dest.read_bytes()), reply["obstruction"])
                    self.assertFalse(reply["proposals"])
                    branch, = reply["impact"]["branches"]
                    self.assertEqual(branch["domain"], "extension")
                    bit, row = (2, 6) if domain == "join" else (0, 4)
                    self.assertEqual(branch["lost_premises"], [dict(bit=bit, previous_rows=[row])])
                    self.assertIn(f"bit {bit} used prior rows [{row}]", reply["notes"][-1])
                    invoke("--counterexample", dest, code=3)
                    continue
                reply = invoke()
                self.assertIsNone(reply["obstruction"])
                impact = reply["impact"]
                self.assertTrue(impact["question_changed"])
                branch, = impact["branches"]
                self.assertEqual(branch["domain"], relation)
                self.assertNotIn("lost_premises", branch)
                self.assertEqual(branch["reading"], "equal")
                self.assertEqual(branch["previous_consumers"][0], "fixed")
                self.assertIsNotNone(branch["carry"])
                kept = branch["carry"]
                self.assertEqual(kept["retained_word"] is not None, domain == "join")
                self.assertEqual(kept["failed_equation"], 3 if domain == "registry" else None)
                self.assertEqual(len(kept["transformed"]), count)
                self.assertNotIn(None, kept["transformed"])
                proposal, = reply["proposals"]
                dest = self.folder / (domain + ".ent")
                invoke("--choose", proposal["id"], "--out", dest)
                for mask in kept["transformed"]:
                    self.assertIn(f"mix {mask};", dest.read_text())
                items.append(Submission(current, dest.read_text()))
                self.assertIn("match both", invoke("--previous-expect", goal, code=3)["notes"][0])
                witness = invoke("--retain", "witness")
                self.assertEqual(witness["impact"]["branches"][0]["carry"]["transformed"], [None] * count)
                self.assertNotEqual(witness["inputs"], reply["inputs"])
        self.replay(items)

    def test_range_gap(self):
        # A constant reader and a nonconstant one agree on every feasible
        # input. Requesting a map must still leave a direct proof available.
        a = dict(inputs=1, equations=["0"], rhs="0", project=["0"], offset="0",
                 observe=["1"], bias="1", id=0)
        b = dict(a, equations=["1"], project=["1"])
        old = dict(format="entalith.observation/1", epoch=3, answer="1", branches=[a])
        now = dict(old, branches=[b])
        self.goal.write_text(json.dumps(now))
        self.source.write_text(unsolved(now))
        original = self.folder / "old.json"
        earlier = self.folder / "old.ent"
        original.write_text(json.dumps(old))
        cert = "certificate stable for alt0 at 3 observes 1 {\n  witness 0;\n  mix 0;\n}\n"
        earlier.write_text(unsolved(old).replace("compose result", cert + "compose result"))
        wanted = self.folder / "map.json"
        command = [sys.executable, "-ISB", ROOT / "bin/entalith-repair", self.source, "--json",
                   "--generate", "--prepared", PREPARED, "--expect", self.goal,
                   "--previous", earlier, "--previous-expect", original]
        process = subprocess.run([*command, "--transport", wanted], capture_output=True, timeout=90)
        self.assertEqual(process.returncode, 2, process.stdout)
        reply = json.loads(process.stdout)
        self.assertTrue(reply["unavailable"])
        self.assertFalse(reply["approved"] or wanted.exists() or reply["obstruction"])
        self.assertIn("Ignoring the equations, current input 1 reads 0", " ".join(reply["notes"]))
        proposal, = reply["proposals"]
        direct = self.folder / "direct.ent"
        subprocess.check_output([*command, "--choose", proposal["id"], "--out", direct], timeout=90)
        self.replay([Submission(Goal(old), earlier.read_text()), Submission(Goal(now), direct.read_text())])

    def test_empty_and_wrong_answers(self):
        async def check(offer):
            for key, goal, *_ in tiny(observed=True):
                if key not in ("0100000", "1100001"):
                    continue
                result = await offer(unsolved(goal), goal, generate=True)
                self.assertFalse(result.proposals)
                self.assertEqual(result.obstruction["kind"], "empty" if key[0] == "0" else "different")
        self.exercise(check)

    def test_cli(self):
        self.source.write_text(contract("paused"))

        def invoke(*args, code=0):
            cmd = [sys.executable, "-ISB", ROOT / "bin/entalith-repair", self.source,
                   "--prepared", PREPARED, "--expect", "reader17", "--json", *args]
            r = subprocess.run(cmd, cwd=self.folder, capture_output=True, timeout=90)
            self.assertEqual(r.returncode, code, r.stderr)
            data = json.loads(r.stdout)
            self.assertIs(data["approved"], False)
            return data
        first = invoke()
        guide = (ROOT / "docs/REPAIR.md").read_text(encoding="utf-8")
        self.assertEqual([x["route"] for x in first["proposals"]], ["join", "exclude"])
        for option in first["proposals"]:
            snippet = option["detail"].split("\nRetire unused steps")[0]
            self.assertIn("```text\n" + snippet + "\n```", guide)
        chosen = first["proposals"][0]
        key = chosen["id"]
        out = self.folder / "copy.ent"
        wrong = invoke("--choose", "join", "--out", out, code=3)
        self.assertIn("64-character proposal ID", wrong["notes"][0])
        self.assertFalse(out.exists())
        missing = invoke("--prepared", self.folder / "not-installed", code=3)
        self.assertIn("--prepared DIR", missing["notes"][0])
        invoke("--choose", key, "--out", out)
        self.assertEqual(digest(out.read_bytes()), chosen["proposed_sha256"])
        invoke("--choose", key, "--out", out, code=3)
        text_copy = self.folder / "selected.ent"
        reply = subprocess.check_output([sys.executable, "-ISB", ROOT / "bin/entalith-repair",
             self.source, "--prepared", PREPARED, "--expect", "reader17",
             "--choose", key, "--out", text_copy], cwd=self.folder, text=True, timeout=90)
        self.assertIn("Wrote join to", reply)
        self.assertNotIn(first["proposals"][1]["id"], reply)
        self.assertEqual(text_copy.read_bytes(), out.read_bytes())
        self.assertEqual(self.source.read_text(), contract("paused"))
        invoke("--choose", key, "--out", out.with_suffix(".vproof"), code=3)
        self.assertFalse(out.with_suffix(".vproof").exists())
        self.source.write_text(contract("stale"))
        refused = self.folder / "stale.ent"
        invoke("--choose", key, "--out", refused, code=3)
        self.assertFalse(refused.exists())
        self.assertEqual(self.source.read_text(), contract("stale"))

    def test_overlapping_or_wrong_edits(self):
        for script in [(Edit(0, "ab", ""), Edit(1, "b", "z")), (Edit(-1, "", "x"),),
                       (Edit(1, "", "y"), Edit(1, "", "x")), (Edit(1, "a", "x"),),
                       (Edit(3, "", "x"),), (Edit(0, "", "x"*16384),), (Edit(0, "a", "π"),)]:
            with self.assertRaises(ValueError):
                apply("ab", script)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path)
    args, rest = parser.parse_known_args()
    PREPARED = args.prepared.resolve()
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
