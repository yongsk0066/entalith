"""Exercise the optional repair service against independent inputs, counts and replay."""
from __future__ import annotations

import argparse
import asyncio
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
from frontend import Analyzer, Prepared
from goals import Goal
from observation_oracle import heterogeneous, outcomes, pairs, tiny
from repair.service import preview
from repair.surface import Edit, apply
from replay import Review, ReviewError, Workspace, digest, installation
from server.submission import Runner, Selection

PREPARED = None


def unsolved(goal):
    lines = ["module Independent;", "import affine;",
             f"contract value = unique bits {goal['answer']} at {goal['epoch']};"]
    for i, b in enumerate(goal["branches"]):
        lines.append(f"branch alt{i} id {b['id']} inputs {b['inputs']} {{")
        for keyword, rows, offset in [("equation", "equations", "rhs"), ("project", "project", "offset"),
                                      ("observe", "observe", "bias")]:
            op = "=" if keyword == "equation" else "xor"
            lines.extend(f"{keyword} {row} {op} {bit};" for row, bit in zip(b[rows], b[offset], strict=True))
        lines.append("}")
    lines.extend(["compose result using agree over branches;", "conclude result;"])
    return "\n".join(lines) + "\n"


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

    def test_bad_producers_and_unsupported_inputs(self):
        async def check(offer):
            for candidate in [(None, ["11"]), ("000", ["11", "01"]), ("100", ["00", "01"]),
                              ("100", ["11"]), ("100", [0, 0]), ("100;\n}", ["11", "01"]), None]:
                with patch("repair.producer.solve", return_value=candidate):
                    bad = contract("recovery").replace("witness 100;", "witness 000;")
                    result = await offer(bad, "recovery", generate=True)
                    self.assertFalse(result.proposals, candidate)
                    self.assertIn("No complete certificate", " ".join(result.notes))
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
        invoke("--choose", key, "--out", out)
        self.assertEqual(digest(out.read_bytes()), chosen["proposed_sha256"])
        invoke("--choose", key, "--out", out, code=3)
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
