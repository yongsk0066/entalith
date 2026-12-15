"""Exercise the contract driver, semantic oracles and data-only handoff."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "experiments/wasm"))
sys.path.insert(2, str(ROOT / "experiments/execution"))
from assembled import PROGRAMS
import analysis_cases
from images import neighbor
from contract_cases import cases, goal, image_bytes
from evidence import BUNDLE_LIMIT, STATUSES, Packet, Snapshot, Submission, pack, run
from goals import Goal, canonical, decode, invocation, observation
import observation_oracle as oracle
from replay import PLAN_LIMIT, Review, ReviewError, Workspace, call, digest

CHECKOUT = None
INDIVIDUAL = False
REPORT = None


def installed():
    return Path(call(["lean", "--print-prefix"], ROOT).decode().strip())


class InputTests(unittest.TestCase):
    def test_json(self):
        for bad in (b'{"x":1,"x":2}', b'{"a":{"x":2,"x":2}}', b'{"x":1e100}',
                    b'{"x":NaN}', b'{"x":-Infinity}', b"[]", b"{}{}", b"[" * 3000):
            with self.subTest(value=bad[:30]), self.assertRaises(ValueError):
                decode(bad)
        self.assertNotEqual(canonical({"code": 0}), canonical({"code": False}))

    def test_goal(self):
        raw = goal(Review.load(), "recovery").description
        for where, value in [
            (["format"], "entalith.observation/0"), (["epoch"], 2**32), (["epoch"], True),
            (["answer"], "00 "), (["witness"], "100"), (["branches"], []),
            (["branches"], raw["branches"] * 5), (["branches", 0, "inputs"], False),
            (["branches", 0, "inputs"], 33), (["branches", 0, "id"], 18),
            (["branches", 1, "id"], -1), (["branches", 1, "mix"], "10"),
            (["branches", 0, "equations"], ["11"]), (["branches", 1, "rhs"], 11),
            (["branches", 1, "project"], []), (["branches", 1, "offset"], "2"),
            (["branches", 1, "observe"], ["1", "1"]), (["branches", 1, "bias"], "1"),
        ]:
            obj = deepcopy(raw)
            node = obj
            for key in where[:-1]:
                node = node[key]
            node[where[-1]] = value
            with self.subTest(field=where), self.assertRaises(ValueError):
                observation(obj)
        parsed = observation(raw)
        self.assertEqual(parsed["branches"][0]["source"]["equations"], [3, 6])
        self.assertEqual(parsed["branches"][0]["source"]["rhs"], 1)
        self.assertEqual(parsed["branches"][1]["view"]["offset"], 3)
        self.assertEqual(observation(decode(canonical(raw))), parsed)

    def test_invocation(self):
        review = Review.load()
        g = goal(review, "neighbor")
        for key, value in [
            ("format", "entalith.wasm/0"), ("export", "memory"), ("build", ".file"),
            ("export", "a"*65), ("export", "é"), ("abi", "i64_i64_to_i32"),
            ("image_sha256", "A"*64), ("events", []), ("events", [["grow", 1]]),
            ("events", [["call", False, 1, 2]]), ("events", [["trap", 2**32, 0]]),
            ("events", [["trap", 0, 0], ["write", 1, 256]]), ("events", [["call", 1, 2]]),
            ("events", [["trap", 1, 2]]*17), ("events", [["jump", 0]]), ("events", [{}]),
            ("events", [[[]]]), ("events", [None]), ("moduleName", "proofs.Product"),
        ]:
            with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                invocation(dict(g.description, **{key: value}))
        for binary in (None, b"", b"x"*1025):
            with self.assertRaisesRegex(ValueError, "artifact"):
                g.request(review, "", binary, check=False)
        for binary in (neighbor() + b"\0", neighbor()[:-1], b"x"*1024):
            with self.assertRaisesRegex(ReviewError, "SHA-256"):
                g.request(review, "", binary, check=False)
        self.assertEqual(invocation(decode(canonical(g.description))), g.expected)

    def test_immutable_views(self):
        review = Review.load()
        for key in ("neighbor", "recovery"):
            original = goal(review, key)
            raw = original.description
            g = Goal(raw)
            item = Submission(g, "", neighbor() if g.wasm else None)
            snap = Snapshot.capture(review, item)
            for view in (raw, g.description, g.expected):
                (view["events"] if g.wasm else view["branches"]).clear()
            item.request(review).clear()
            self.assertEqual(g.description, original.description)
            self.assertEqual(g.expected, original.expected)
            self.assertEqual(Snapshot.capture(review, item), snap)
            self.assertNotEqual(Snapshot.capture(review, Submission(g, "", item.artifact, True)).identity,
                                snap.identity)
            with self.assertRaises(TypeError):
                Submission(g, "", bytearray(b"x"))
        with self.assertRaises(ValueError):
            Goal.from_file(canonical(goal(review, "reader17").description))

    def test_goal_budget(self):
        # Each branch has 37 fixed records for a 16-bit answer plus one
        # record per equation and projection. Exactly 256 records fit.
        b = {"inputs": 32, "equations": ["0"*32]*16, "rhs": "0"*16,
             "project": ["0"*32]*10, "offset": "0"*10,
             "observe": ["0"*10]*16, "bias": "1"*16}
        raw = {"format": "entalith.observation/1", "answer": "1"*16, "epoch": 2**32 - 1,
               "branches": [dict(b, id=2**32 - 1 - i) for i in range(4)]}
        with self.assertRaisesRegex(ValueError, "normalized records"):
            observation(raw)
        raw["branches"][0].update(equations=b["equations"][:-1], rhs="0"*15)
        self.assertEqual(len(observation(raw)["branches"]), 4)

    def test_staging_dependencies(self):
        review = Review.load()
        # Exercise the scheduler with an isolated graph. No experimental
        # sources pass to Lean or to a production review.
        review.sources.update({
            "Test/A.lean": b"import Test.B\nimport Test.C\n",
            "Test/B.lean": b"import Test.D\n",
            "Test/C.lean": b"import Test.D\n",
            "Test/D.lean": b"import Init\n",
            "Test/Cycle.lean": b"import Test.Cycle\n",
            "Test/Missing.lean": b"import Test.D\nimport Test.Unknown\n",
        })
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(review, Path(tmp), installed=installed())

            def compiler(args, cwd, env):
                name = Path(args[-1]).stem
                if name in ("B", "C"):
                    self.assertIn("Test.D", ws.built)
                elif name == "A":
                    self.assertTrue({"Test.B", "Test.C"} <= ws.built)
                self.assertEqual((cwd / args[-1]).read_bytes(), review.sources[args[-1]])

            with patch("replay.call", side_effect=compiler) as process:
                with self.assertRaises(ValueError):
                    ws.stage("Test.Cycle")
                with self.assertRaises(ReviewError):
                    ws.stage("Test.Missing")
                process.assert_not_called()
                ws.stage("Test.A")
                ws.stage("Test.C")
                self.assertEqual(process.call_count, 4)
            failed = Workspace(review, Path(tmp), installed=installed())
            with patch("replay.call", side_effect=RuntimeError("build failed")):
                with self.assertRaises(RuntimeError):
                    failed.stage("Test.A")
                self.assertEqual(failed.built, set())

    def test_never_select_tools_from_a_submission(self):
        review = Review.load()
        g = goal(review, "recovery")
        for text in ["x" * (PLAN_LIMIT + 1), "by λ"]:
            with self.assertRaises(ValueError):
                Submission(g, text).request(review)
        with self.assertRaises(ValueError):
            Submission(g, "", b"x").request(review)
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp)
            prefix = installed()
            with patch.dict(os.environ, {"LEAN_PATH": "untrusted", "ELAN_TOOLCHAIN": "unknown"}):
                ws = Workspace(review, here, installed=prefix, approved_imports=here)
            self.assertEqual(ws.env["PATH"], str(prefix.resolve() / "bin"))
            self.assertEqual(ws.env["LEAN_PATH"], str(here))
            self.assertNotIn("ELAN_TOOLCHAIN", ws.env)
            (here / "Recovery.lean").write_text("import Lean\n")
            with self.assertRaisesRegex(ReviewError, "reviewed input changed"):
                ws.stage("Recovery")
            with self.assertRaisesRegex(ReviewError, "unreviewed module"):
                ws.stage("Other")


class LanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = review = Review.load()
        cls.tmp = tmp = tempfile.TemporaryDirectory(prefix="contract-tests-")
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        imports = None
        if CHECKOUT:
            imports = root / "installed"
            imports.mkdir()
            for module in review.lock["qristal"]["modules"]:
                (imports / f"{module}.lean").write_bytes(review.upstream(CHECKOUT, module))
        cls.prefix = installed()
        cls.imports = imports
        cls.work = root / "build"
        cls.work.mkdir()
        cls.ws = Workspace(review, cls.work, installed=cls.prefix, approved_imports=imports)
        cls.image = image_bytes(review)
        matrix = cases(review, CHECKOUT is not None, cls.image, neighbor())
        cls.rows = {c.name: c for c in matrix}
        if len(matrix) != len(cls.rows):
            raise AssertionError("duplicate case")
        reports = run(cls.ws, [c.submission for c in matrix])
        cls.reports = dict(zip(cls.rows, reports, strict=True))
        if REPORT:
            REPORT.write_text(json.dumps(cls.reports, indent=2, sort_keys=True) + "\n")

    def test_verdicts(self):
        counts = Counter()
        for name, c in self.rows.items():
            item = c.submission
            r = self.reports[name]
            with self.subTest(case=name):
                self.assertEqual(r["code"], c.code, r.get("reason"))
                self.assertEqual(r["goal_sha256"], digest(canonical(item.goal.description)))
                self.assertEqual(r["inputs_sha256"], Snapshot.capture(self.review, item).identity)
                if item.goal.expected is not None and "model" in r:
                    self.assertEqual(item.goal.expected, r["model"]["target"])
                self.assertIn(c.reason, r.get("reason", ""))
                self.assertEqual(r["approved"], not c.code and not item.check)
                expected = "TYPED" if not c.code and item.check else STATUSES[c.code]
                self.assertEqual(r["status"], expected)
                counts[c.group, r["status"]] += 1
                if item.check:
                    self.assertNotIn("checked", r)
                    self.assertIn("typed", r)
                if c.code and (item.artifact is None or item.goal.wasm):
                    pos = r["span"]
                    self.assertGreaterEqual(pos["line"], 1)
                    self.assertGreaterEqual(pos["column"], 1)
                    self.assertGreaterEqual(pos["end_column"], pos["column"])
                    if c.token:
                        text = item.source.split("\n")[pos["line"] - 1]
                        self.assertEqual(text[pos["column"]-1:pos["end_column"]-1], c.token)
                if r["approved"]:
                    self.assertLessEqual(set(r["statement"]), set(r["dependencies"]))
                    self.assertLessEqual(set(r["axioms"]), {"propext", "Quot.sound"})
                    self.assertEqual([s["theorem"] for s in r["derivation"]], r["used"])
                    self.assertEqual(r["checked"][-1], r["goal"])
                else:
                    with self.assertRaises(ValueError):
                        pack(item, r)
        example_names = {p.stem for p in (ROOT / "contracts").glob("*.ent")}
        if not CHECKOUT:
            example_names.remove("upstream")
        self.assertEqual({n for n, c in self.rows.items() if c.group == "example"}, example_names)
        page = (ROOT / "docs/VALIDATION.md").read_text().splitlines()
        labels = {"example": "Contracts with Qristal" if CHECKOUT else "Local contracts",
                  "syntax": "Syntax and typing", "semantic": "Semantic edits", "trace": "Execution edits"}
        for group, title in labels.items():
            row = [counts[group, s] for s in (*STATUSES, "TYPED")]
            expected = f"| {title} | {sum(row)} | " + " | ".join(map(str, row)) + " |"
            self.assertEqual([x for x in page if x.startswith(f"| {title} |")], [expected])
            print(expected, flush=True)
        self.assertGreaterEqual(sum(c.group == "syntax" for c in self.rows.values()), 20)
        self.assertGreaterEqual(sum(c.group == "semantic" for c in self.rows.values()), 10)

    def test_shared_analysis(self):
        analysis_cases.exercise(self)

    def test_locations_and_meaning(self):
        r = self.reports
        language = (ROOT / "docs/LANGUAGE.md").read_text()
        for kind, filename in (("json", "goals/parity.json"), ("text", "contracts/parity.ent"),
                               ("json", "goals/neighbor.json"), ("text", "contracts/neighbor.ent")):
            self.assertIn(f"```{kind}\n{(ROOT / filename).read_text()}```", language)
        for form in ("iterate", "reverse-certificates"):
            for key in ("checked", "used", "statement", "dependencies", "axioms"):
                self.assertEqual(r[form][key], r["recovery"][key])
        self.assertEqual(r["family"]["statement"], r["telemetry"]["statement"])
        self.assertEqual([s["generated"] for s in r["family"]["derivation"]], [True]*3 + [False])
        self.assertEqual(r["missing-first"]["checked"], [])
        self.assertNotIn("advisories", r["missing-first"])
        self.assertIn("add a certificate for west", r["missing-first"]["hint"])
        self.assertEqual(r["bad-after-gap"]["checked"], [])
        self.assertIn("witness does not satisfy", r["bad-after-gap"]["advisories"][0]["reason"])
        self.assertEqual(r["gaps"]["advisories"][0]["reason"], "missing certificate for east")
        self.assertEqual(r["missing-last"]["checked"], r["recovery"]["checked"][:2])
        self.assertEqual(r["paused"]["required"], "Reader.Right")
        self.assertIn("right", r["paused"]["hint"])
        self.assertEqual(r["paused"]["affected"], ["answer", "payload"])
        self.assertEqual(r["paused"]["checked"], r["covered"]["checked"][:5])
        self.assertEqual(r["stale"]["checked"][-1], "Reader.RightLater")
        self.assertEqual(r["covered"]["statement"], r["exclude"]["statement"])
        self.assertEqual(r["covered"]["checked"], r["crlf"]["checked"])
        self.assertEqual(r["recovery"]["checked"], r["second-witness"]["checked"])
        self.assertEqual(r["witness"]["affected"], ["l", "a", "left", "result", "payload"])
        self.assertEqual(r["changed-decoder"]["affected"], ["right", "result", "payload"])
        self.assertEqual(len(r["changed-decoder"]["checked"]), 3)
        self.assertEqual(r["recovery"]["checked"][:2], r["missing-view"]["checked"])
        self.assertIn("Aligned east", r["missing-view"]["hint"])
        self.assertEqual(r["parity"]["model"]["certificates"][0]["stage"], "observation")
        self.assertEqual(r["image"]["matched_image"], "Product.image")
        self.assertEqual(len(self.image), 903)
        expected = json.loads((ROOT / "experiments/wasm/inspection.json").read_text())["product"]
        self.assertEqual(digest(self.image), expected["sha256"])
        self.assertNotIn("matched_image", r["forged-header"])
        for name, count in (("recovery", 3), ("telemetry", 8), ("parity", 2)):
            item = self.rows[name].submission
            answers = oracle.outcomes(item.goal.description)
            self.assertEqual(answers, [item.goal.description["answer"]] * count)
            deps = r[name]["dependencies"]
            self.assertIn("Entalith.Observation.Contract", r[name]["statement"])
            self.assertNotIn("Entalith.Observation.certified", r[name]["statement"])
            self.assertFalse(any(n.startswith(("Reference.", "Affine.", "Qristal.")) for n in deps))
        self.assertNotIn("Entalith.Observation.certifiedView", r["parity"]["statement"])
        self.assertIn("Entalith.Observation.certifiedView", r["parity"]["dependencies"])
        if CHECKOUT:
            self.assertEqual(r["upstream"]["statement"], r["covered"]["statement"])
            self.assertIn("Qristal.Recovery.geometry_cover_payload", r["upstream"]["dependencies"])

    def test_execution_records(self):
        text = (ROOT / "docs/VALIDATION.md").read_text()
        table = text.split("### Execution proofs\n", 1)[1].split("\n### ", 1)[0]
        expected = []
        for name in ("product", "repeat", "accumulate", "session", "neighbor"):
            r = self.reports[name]
            self.assertTrue(r["approved"])
            self.assertEqual(set(r["axioms"]), {"propext", "Quot.sound"})
            expected.append(f"| [{name}](../contracts/{name}.ent) | {len(r['derivation'])} "
                            f"| {len(r['statement']):,} | {len(r['dependencies']):,} |")
        self.assertEqual([line for line in table.splitlines() if line.startswith("| [")], expected)
        for key in ("statement", "dependencies"):
            self.assertEqual(self.reports["session"][key], self.reports["neighbor"][key])

    def test_assembled_traces(self):
        # Programs from a separate assembler. They have no registered
        # goals, image constants in Lean or application-specific rules.
        folder = ROOT / "experiments/execution"
        items = []
        for name, (_, binary) in PROGRAMS.items():
            g = Goal.select(self.review, str(folder / f"{name}.json"))
            src = (folder / f"{name}.ent").read_text(encoding="ascii")
            self.assertEqual(g.description["image_sha256"], digest(binary))
            items.append(Submission(g, src, binary))
            # Assert the other program's byte after the trap. Editing
            # both data files gets through matching but fails execution.
            wrong = deepcopy(g.description)
            byte = wrong["events"][3]
            self.assertEqual(byte[:2], ["byte", 65535])
            old = byte[2]
            byte[2] = 3 - old
            new = src.replace(f"byte 65535 equals {old};", f"byte 65535 equals {byte[2]};", 1)
            items.append(Submission(Goal(wrong), new, binary))
        reports = run(self.ws, items)
        for yes, no in zip(reports[::2], reports[1::2], strict=True):
            self.assertTrue(yes["approved"], yes.get("reason"))
            self.assertFalse(no["approved"])
            self.assertEqual(no["span"]["line"], 9)
            self.assertIn("differs from memory", no["reason"])
            self.assertNotIn("matched_image", no)

    def test_decode_locations(self):
        # All files are selected by their own digest. These failures
        # must come from decoding, independently of the image identity.
        original = neighbor()
        item = self.rows["neighbor"].submission
        requests = []
        changes = [
            ("60027f7f", "60027e7f", "sections 1 and 3"),
            ("0170010101", "0170010102", "section 5"),
            ("6e65696768", "6e65696769", "section 7"),
            ("0a150113", "0a150213", "one function body"),
            ("01017f20", "01017e20", "additional i32 local"),
            ("20013a", "200136", "instructions"),
            ("3a0000", "2d0000", "stack height"),
            ("0b012a", "0b022a", "section 11"),
        ]
        for old, new, _ in changes:
            binary = original.replace(bytes.fromhex(old), bytes.fromhex(new), 1)
            self.assertNotEqual(binary, original)
            raw = dict(item.goal.description, image_sha256=digest(binary))
            requests.append(Submission(Goal(raw), item.source, binary))
        for (_, _, reason), answer in zip(changes, run(self.ws, requests), strict=True):
            with self.subTest(reason=reason):
                self.assertEqual(answer["status"], "REJECTED")
                self.assertIn(reason, answer["reason"])
                self.assertEqual(answer["span"]["line"], 3)

    def test_execution_limits(self):
        # A legal body of 128 operations, and the same program with one
        # extra eqz. Size padding is an actual in-bounds data segment.
        def leb(n):
            return bytes([n]) if n < 128 else bytes([128 + n % 128, n // 128])

        def section(code, data):
            return bytes([code]) + leb(len(data)) + data

        def program(extra):
            src = neighbor().split(b"\x0a\x15")[0]
            ops = b"\x41\x00\x21\x02" * 63 + b"\x02\x40\x0b\x20\x00\x45" + b"\x45"*extra
            body = b"\x01\x01\x7f" + ops + b"\x0b"
            src += section(10, b"\x01" + leb(len(body)) + body)
            n = 1024 - len(src) - 10
            return src + section(11, b"\x01\x00\x41\x00\x0b" + leb(n) + bytes(n))

        base = self.rows["neighbor"].submission.goal.description
        at = program(0)
        over = program(1)
        self.assertEqual((len(at), len(over)), (1024, 1024))
        small = neighbor().replace(b"\x05\x03\x01\x00\x01", b"\x05\x03\x01\x00\x00")
        stack = neighbor().replace(b"\x3a", b"\x2d")
        source = "\n".join(["module Limits;", "import wasm;",
                            "contract edge = invoke neighbor abi i32_i32_to_i32 build hand_v1;",
                            "trace t {", *(["pages 1;"] * 15), "call 0 0 returns 1;",
                            "}", "claim p using execute(t);", "conclude p;"])
        items = []
        for binary in (at, over, small, stack):
            obj = dict(base, image_sha256=digest(binary),
                       events=[["pages", 1]]*15 + [["call", 0, 0, 1]])
            items.append(Submission(Goal(obj), source, binary))
        items.append(Submission(items[0].goal, source.replace("call", "pages 1;\ncall"), at))
        good, excess, missed, invalid, many = run(self.ws, items)
        self.assertTrue(good["approved"], good.get("reason"))
        for row, message in [(excess, "128 operations"), (missed, "does not fit"),
                             (invalid, "does not decode"), (many, "1..16 events")]:
            self.assertFalse(row["approved"])
            self.assertIn(message, row["reason"])

    def test_trace_boundary(self):
        r = self.reports
        for name in ("session", "neighbor", "wasm-new-byte", "relabeled", "wasm-actual"):
            report = r[name]
            self.assertIn("Entalith.Wasm.Trace.Contract", report["statement"])
            self.assertNotIn("Entalith.Wasm.Trace.verified", report["statement"])
            self.assertNotIn("Entalith.Wasm.Trace.maxOps", report["statement"])
            self.assertIn("Entalith.Wasm.Trace.maxOps", report["dependencies"])
            self.assertIn("Entalith.Wasm.Trace.verified", report["dependencies"])
            self.assertFalse(any(n.startswith(("Accumulator.", "Product.", "Reference."))
                                 for n in report["dependencies"]))
            self.assertEqual(report["model"]["target"], self.rows[name].submission.goal.expected)
        self.assertEqual(r["session"]["artifact_sha256"], r["accumulate"]["artifact_sha256"])
        self.assertEqual(r["wasm-table"]["span"]["line"], 14)
        self.assertEqual(r["wasm-table"]["affected"], ["rounds", "checked", "result"])
        self.assertEqual(r["wasm-rollback"]["span"]["line"], 9)
        self.assertEqual(r["wasm-rollback"]["checked"], [])
        self.assertEqual(r["wasm-typed"]["status"], "TYPED")
        self.assertEqual(r["neighbor"]["matched_image"], "goal SHA-256")
        for key in ("wasm-typed", "wasm-rollback", "wasm-gap", "wasm-short"):
            self.assertNotIn("matched_image", r[key])
        item = self.rows["neighbor"].submission
        data = pack(item, r["neighbor"])
        for name in ("relabeled", "wasm-new-byte", "wasm-rollback"):
            with self.assertRaisesRegex(ReviewError, "independent goal"):
                Packet.read(self.review, self.rows[name].submission.goal, data)
        envelope = decode(data)
        envelope["image_hex"] = (neighbor()[:-1] + b"+").hex()
        forged = Packet.read(self.review, item.goal, canonical(envelope))
        with self.assertRaisesRegex(ReviewError, "SHA-256"):
            forged.item.request(self.review)
        # A corrupt rendering of the independently selected input cannot pass.
        for field, value in (("packed_hex", "1"), ("target", r["relabeled"]["model"]["target"])):
            bad = deepcopy(r["neighbor"])
            bad["model"][field] = value
            reply = {"input": item.request(self.review), "report": bad}
            with patch.object(self.ws, "run_requests", return_value=[reply]):
                with self.assertRaisesRegex(ReviewError, "elaborated"):
                    run(self.ws, [item])

    def test_independent_event_goals(self):
        names = ["wasm-table", "wasm-actual"]
        expected = {
            "wasm-table": "0b5ba8de449f97aa5ff659875df0721586bbea26d63557f52f0b60a585fc9652",
            "wasm-actual": "75a897995c036f543645132937b9379f9be20ba80ab156d11db3c5b72c5f5507",
        }
        for reverse in (False, True):
            matrix = cases(self.review, False, self.image, neighbor(), actual_first=reverse)
            pair = [c for c in matrix if c.name in expected]
            self.assertEqual([c.name for c in pair], names[::-1] if reverse else names)
            with tempfile.TemporaryDirectory() as tmp:
                items = []
                for c in pair:
                    item = c.submission
                    path = Path(tmp) / (c.name + ".json")
                    path.write_bytes(canonical(item.goal.description) + b"\n")
                    independent = Goal.select(self.review, str(path))
                    self.assertEqual(independent.identity, expected[c.name])
                    items.append(Submission(independent, item.source, item.artifact))
                for c, r in zip(pair, run(self.ws, items), strict=True):
                    self.assertEqual(r, self.reports[c.name])
                    self.assertEqual(r["approved"], c.name == "wasm-actual")
                    self.assertEqual(r["goal_sha256"], expected[c.name])
                    value = r["model"]["target"]["events"][8]["call"]["value"]
                    if c.name == "wasm-table":
                        self.assertEqual((value, r["line"]), (28, 14))
                        self.assertIn("expected return 28, observed 29", r["reason"])
                    else:
                        self.assertEqual(value, 29)

    def test_rejected_input_binding(self):
        item = self.rows["wasm-table"].submission
        other = self.rows["wasm-actual"].submission
        rejected = self.reports["wasm-table"]
        for key in ("subject", "plan", "typesOnly", "review"):
            changed = item.request(self.review)
            changed[key] = {"typesOnly": True, "review": {}}.get(key, other.request(self.review)[key])
            reply = {"input": changed, "report": rejected}
            with patch.object(self.ws, "run_requests", return_value=[reply]):
                with self.assertRaisesRegex(ReviewError, "elaborated request"):
                    run(self.ws, [item])
        corrupt = dict(rejected, model=self.reports["wasm-actual"]["model"])
        reply = {"input": item.request(self.review), "report": corrupt}
        with patch.object(self.ws, "run_requests", return_value=[reply]):
            with self.assertRaisesRegex(ReviewError, "elaborated model"):
                run(self.ws, [item])

    def test_reference_types(self):
        # Compare the actual goal reader and term builder with fixed reference
        # theorems. No source text, certificate or submitted result is needed.
        targets = ["recovery", "parity", "gate", "gate-swapped"]
        requests = [self.rows[name].submission.goal.request(self.review, "", None, check=False)
                    for name in targets]
        for name in ("session", "neighbor", "relabeled"):
            item = self.rows[name].submission
            requests.append(item.goal.request(self.review, "", item.artifact, check=False))
        self.ws.stage("proofs.Observation")
        self.ws.stage("language.ObservationGoal")
        for name in targets:
            (self.work / f"{name}.json").write_bytes(self.rows[name].submission.goal.raw)
        self.ws.stage("review.AccumulatorImage")
        self.ws.stage("library.wasm.Trace")
        (self.work / "tests").mkdir(exist_ok=True)
        path = Path("tests/TraceReference.lean")
        (self.work / path).write_bytes((ROOT / path).read_bytes())
        call([self.ws.lean, "-DwarningAsError=true", "-DautoImplicit=false",
              "-o", str(path.with_suffix(".olean")), str(path)], self.work, self.ws.env)
        (self.work / "references.json").write_bytes(canonical(requests))
        (self.work / "Reference.lean").write_bytes((ROOT / "tests/Reference.lean").read_bytes())
        output = call([self.ws.lean, "-DwarningAsError=true", "-DautoImplicit=false",
                       "--run", "Reference.lean", "references.json",
                       *(f"{name}.json" for name in targets)], self.work, self.ws.env)
        self.assertEqual(output.decode().splitlines(), [
            "Reference.twoViews", "Reference.publicParity", "Reference.mixed", "Reference.lateSample",
            "Reference.session", "Reference.neighbor", "Reference.relabeled"])

    def test_mixed_feasibility(self):
        r = self.reports
        for key in ("used", "statement", "dependencies", "axioms", "checked"):
            self.assertEqual(r["gate"][key], r["gate-expanded"][key])
        self.assertEqual(r["gate"]["checked"][:2], ["Aligned live = 1 at 5", "Vacant dead at 5"])
        self.assertEqual(r["gate-swapped"]["checked"][:2], r["gate"]["checked"][:2][::-1])
        self.assertEqual(r["no-sample"]["checked"], ["Vacant dead at 5"])
        self.assertNotIn("input", r["gate"]["model"]["certificates"][1])
        self.assertIn("Entalith.Binary.contradiction", r["gate"]["dependencies"])
        self.assertIn("Entalith.Observation.consVacant", r["gate"]["dependencies"])
        self.assertNotIn("Entalith.Observation.Vacant", r["gate"]["statement"])
        self.assertEqual(r["wrong-refutation"]["affected"], ["absent", "empty", "whole", "alarm"])
        self.assertEqual(r["wrong-refutation"]["checked"], ["Aligned live = 1 at 5"])
        self.assertIn("contradiction", r["omitted-refutation"]["hint"])
        for name, possible in (("gate", ["1"]), ("gate-swapped", ["1"]), ("no-sample", []),
                               ("false-omission", ["1", "0"])):
            self.assertEqual(oracle.outcomes(self.rows[name].submission.goal.description), possible)

    def test_all_one_bit_cases(self):
        for observed in (False, True):
            matrix = list(oracle.tiny(observed=observed))
            counts = Counter()
            for start in range(0, len(matrix), 32):
                batch = matrix[start:start+32]
                items = [Submission(Goal(g), p) for _, g, p, _, _ in batch]
                replies = run(self.ws, items)
                for (key, _, _, truth, expected), row in zip(batch, replies, strict=True):
                    with self.subTest(observed=observed, key=key):
                        self.assertEqual(row["code"], 0 if expected else 1, row.get("reason"))
                        self.assertEqual(row["approved"], expected)
                        counts[truth, row["approved"]] += 1
            self.assertEqual(counts[False, True], 0)
            self.assertEqual(counts[False, False], 84)
            self.assertEqual(counts[True, False], 0 if observed else 4)
            self.assertEqual(counts[True, True], 44 if observed else 40)
            print(f"observed={observed}  {counts[True, True]}/44 confirmed, 84/84 false rejected",
                  flush=True)

    def test_changed_population(self):
        """Identical name lists can hide a different interpretation of the same goal."""
        item = self.rows["covered"].submission
        old = self.reports["covered"]
        data = pack(item, old)
        # Build a second, explicitly different review in isolation. Switch one
        # feasible word and update the separate hand proof that mentions it.
        edits = {
            "review/Reader.lean": ("w.word = .left ∨ w.word = .right".encode(),
                                   "w.word = .left ∨ w.word = .twin".encode(), 1),
            "proofs/Baseline.lean": (b".right", b".twin", 3),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lock = (ROOT / "review/inputs.toml").read_bytes()
            for name, original in self.review.sources.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                revised = original
                if name in edits:
                    before, after, count = edits[name]
                    self.assertEqual(original.count(before), count)
                    revised = original.replace(before, after)
                    self.assertEqual(lock.count(digest(original).encode()), 1)
                    lock = lock.replace(digest(original).encode(), digest(revised).encode())
                path.write_bytes(revised)
            (root / "review/inputs.toml").write_bytes(lock)
            review = Review.load(root)
            with self.assertRaisesRegex(ReviewError, "different review"):
                Packet.read(review, item.goal, data, source=item.source)
            build = root / "build"
            build.mkdir()
            ws = Workspace(review, build, installed=self.prefix)
            fresh, = run(ws, [item])
            for env, included, excluded in [(self.ws, "right", "twin"), (ws, "twin", "right")]:
                probe = env.work / "Population.lean"
                probe.write_text("import review.Reader\nopen Reader\n"
                                 f"example : accepted 17 ⟨17, .{included}⟩ := ⟨rfl, .inr rfl⟩\n"
                                 f"example : ¬ accepted 17 ⟨17, .{excluded}⟩ := by\n"
                                 "  rintro ⟨_,h | h⟩ <;> cases h\n", encoding="utf-8")
                call([env.lean, "-DautoImplicit=false", "-DwarningAsError=true", probe], env.work, env.env)
        self.assertTrue(fresh["approved"])
        for field in ("status", "goal_sha256", "source_sha256", "statement", "dependencies", "derivation"):
            self.assertEqual(fresh[field], old[field], field)
        for field in ("review_sha256", "inputs_sha256"):
            self.assertNotEqual(fresh[field], old[field], field)
        self.assertNotEqual(pack(item, fresh), data)

    def test_packet(self):
        for name in ("covered", "recovery", "telemetry", "parity", "gate", "image",
                     "repeat", "accumulate", "session", "neighbor"):
            item = self.rows[name].submission
            data = pack(item, self.reports[name])
            packet = Packet.read(self.review, item.goal, data, source=item.source, artifact=item.artifact)
            self.assertEqual(packet.item, item)
            with self.assertRaisesRegex(ReviewError, "different submission"):
                pack(Submission(item.goal, item.source + " ", item.artifact), self.reports[name])
            self.assertEqual(packet.compare(self.reports[name])["status"], "AUDITED")
            with self.assertRaisesRegex(ReviewError, "supplied source"):
                Packet.read(self.review, item.goal, data, source=item.source + " ")
            with self.assertRaisesRegex(ReviewError, "supplied artifact"):
                Packet.read(self.review, item.goal, data, artifact=b"")
            with self.assertRaisesRegex(ReviewError, "independent goal"):
                Packet.read(self.review, goal(self.review, "reader18"), data)

    def test_published_bundle(self):
        # Timing varies. Its review, bundle identity and aggregation must
        # agree across a clean build, the batch and the publication.
        editor = ROOT / "experiments/editor/results.json"
        session = json.loads(editor.read_bytes())["per_session"]
        reader = pack(self.rows["covered"].submission, self.reports["covered"])
        self.assertEqual(session["review"], self.review.identity)
        self.assertEqual(session["reader_bundle"], digest(reader))

        path = ROOT / "experiments/authoring"
        sample = json.loads((path / "timing.json").read_bytes())
        item = self.rows["recovery"].submission
        data = pack(item, self.reports["recovery"])
        self.assertEqual(sample["review"], self.review.identity)
        self.assertEqual(sample["bundle"], digest(data))
        self.assertEqual(sample["bytes"], len(data))
        prose = (path / "README.md").read_text()
        self.assertIn(f"{len(data):,}-byte recovery bundle", prose)
        for key in ("fresh", "same_workspace"):
            times = sample["seconds"][key]
            self.assertEqual(len(times), 5)
            self.assertTrue(all(t > 0 for t in times))
            self.assertEqual(sample["medians"][key], median(times))
            self.assertIn(f"{median(times):.3f} seconds", prose)

    def test_reject_bundle_metadata(self):
        item = self.rows["recovery"].submission
        good = self.reports["recovery"]
        data = pack(item, good)
        damaged = [
            (b"{}" + data, ValueError),
            (b" " * (BUNDLE_LIMIT + 1), ValueError),
            (b'{"report":{},' + data[1:], ValueError),
            (data.replace(b"entalith.proof/1", b"entalith.proof/0"), ValueError),
            (data + b" ", ReviewError),
        ]
        for path, replacement in (
            (("assumptions", "scope"), "all images"), (("assumptions", "axioms"), []),
            (("assumptions", "review_sha256"), "old"), (("assumptions", "policy"), "external"),
            (("assumptions", "lean_commit"), "old"), (("goal", "epoch"), 18),
            (("report", "code"), False), (("report", "approved"), 1),
            (("report", "dependencies"), []), (("report", "statement"), []),
            (("report", "checked"), []), (("report", "model", "target", "epoch"), 18),
            (("report", "derivation", 0, "theorem"), "Other.rule"),
            (("report", "derivation", 0, "span", "line"), 9000),
            (("report", "source_sha256"), ""), (("report", "inputs_sha256"), ""),
            (("report", "extra"), True),
        ):
            obj = decode(data)
            field = obj
            for key in path[:-1]:
                field = field[key]
            field[path[-1]] = replacement
            damaged.append((canonical(obj) + b"\n", ReviewError))
        for i, (raw, error) in enumerate(damaged):
            with self.subTest(case=i), self.assertRaises(error):
                Packet.read(self.review, item.goal, raw).compare(good)

    def test_replay_forged_success(self):
        # Give the attacker a genuine result and let them recompute the
        # unkeyed source digest. The kernel must check the substituted plan.
        packets = []
        for name, edit in [("recovery", "witness"), ("recovery", "missing-view"),
                           ("covered", "host-command"), ("covered", "stale"), ("image", "changed-image"),
                           ("gate", "wrong-refutation")]:
            original = self.rows[name].submission
            changed = self.rows[edit].submission
            obj = decode(pack(original, self.reports[name]))
            obj["source"] = changed.source
            obj["report"]["source_sha256"] = digest(changed.source.encode())
            if changed.artifact:
                obj["image_hex"] = changed.artifact.hex()
                obj["report"]["artifact_sha256"] = digest(changed.artifact)
            packet = Packet.read(self.review, original.goal, canonical(obj) + b"\n")
            packets.append(packet)
        replies = run(self.ws, [p.item for p in packets])
        self.assertEqual([r["code"] for r in replies], [1, 2, 3, 1, 1, 1])
        for p, fresh in zip(packets, replies, strict=True):
            rejected = p.compare(fresh)
            self.assertEqual(rejected["status"], "REJECTED")
            self.assertFalse(rejected["approved"])

    def test_separate_cli(self):
        if not INDIVIDUAL:
            self.skipTest("use --individual for additional fresh CLI invocations")
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp)
            # Only the interpreter is discoverable on the parent's PATH.
            (outside / "python3").symlink_to(sys.executable)
            (outside / "json.py").write_text("raise RuntimeError('unexpected Python import')\n")
            env = dict(os.environ, PATH=str(outside), PYTHONPATH=str(outside),
                       LEAN_PATH=str(outside), ELAN_TOOLCHAIN="unrelated", LEAN_SYSROOT=str(outside))

            def cli(code, *args):
                completed = subprocess.run([ROOT / "bin/entalith", *args, "--lean-prefix", self.prefix],
                                           cwd=outside, env=env, capture_output=True,
                                           stdin=subprocess.DEVNULL, timeout=300)
                self.assertEqual(completed.returncode, code,
                                 (completed.stdout + completed.stderr).decode()[-600:])
                return completed.stdout.decode()

            paths = ROOT / "contracts"
            pair = cli(1, "explain", paths / "paused.ent", paths / "covered.ent",
                       paths / "stale.ent", "--expect", "reader17")
            for fragment in ("OPEN  reader17", "join.branchB requires Reader.Right",
                             "ACCEPTED  reader17", "REJECTED  reader17", "Reader.RightLater"):
                self.assertIn(fragment, pair)
            excerpt = "\n".join(pair[pair.index("OPEN  reader17"):].splitlines()[:5])
            self.assertIn(f"```text\n{excerpt}\n```", (ROOT / "README.md").read_text())
            edge, identity = paths / "neighbor.ent", ROOT / "goals/neighbor.json"
            image = outside / "neighbor.wasm"
            image.write_bytes(neighbor())
            packet = outside / "edge.vproof"
            cli(3, "verify", edge, "--expect", identity)
            cli(0, "verify", edge, "--expect", identity, "--artifact", image, "--bundle", packet)
            audited = cli(0, "audit", packet, "--expect", identity)
            self.assertIn("build label hand_v1", audited.splitlines()[0])
            self.assertIn("matched embedded image", audited.splitlines()[1])
            self.assertIn(digest(neighbor()), audited.splitlines()[1])
            image.write_bytes(neighbor()[:-1])
            mismatch = decode(cli(1, "verify", edge, "--expect", identity,
                                  "--artifact", image, "--json").encode())
            self.assertEqual(mismatch["goal_sha256"], self.reports["neighbor"]["goal_sha256"])
            self.assertFalse(mismatch["approved"])
            self.assertIn("goal SHA-256", mismatch["reason"])
            refused = decode(cli(1, "audit", packet, "--source", edge, "--expect", identity,
                                 "--artifact", image, "--json").encode())
            for answer in (mismatch, refused):
                self.assertEqual(answer["source_sha256"], digest(edge.read_bytes()))
                self.assertEqual(answer["artifact_sha256"], digest(image.read_bytes()))
                self.assertEqual(answer["review_sha256"], self.review.identity)
                self.assertNotIn("matched_image", answer)
                self.assertNotIn("inputs_sha256", answer)
                self.assertNotIn("checked", answer)
            self.assertEqual(refused["bundle_sha256"], digest(packet.read_bytes()))
            pair = decode(cli(1, "check", edge, edge, "--expect", identity, "--artifact", image,
                              "--json").encode())
            self.assertEqual(pair["sources_sha256"], [mismatch["source_sha256"]]*2)
            source = paths / "recovery.ent"
            expect = ROOT / "goals/recovery.json"
            bundle = outside / "audit.vproof"
            bad = outside / "example.ent"
            bad.write_text(self.rows["witness"].submission.source)
            typed = json.loads(cli(0, "check", bad, "--expect", expect, "--json"))
            self.assertEqual(typed["status"], "TYPED")
            self.assertFalse(typed["approved"])
            cli(1, "verify", bad, "--expect", expect, "--bundle", bundle)
            self.assertFalse(bundle.exists())
            cli(0, "verify", source, "--expect", expect, "--bundle", bundle)
            before = bundle.read_bytes()
            occupied = json.loads(cli(3, "verify", source, "--expect", expect,
                                      "--bundle", bundle, "--json"))
            self.assertIn("already exists", occupied["reason"])
            self.assertEqual(bundle.read_bytes(), before)
            missing = json.loads(cli(3, "verify", source, "--expect", expect,
                                     "--bundle", outside / "none/x", "--json"))
            self.assertIn("directory does not exist", missing["reason"])
            single = decode(bundle.read_bytes())
            self.assertEqual(single["report"], self.reports["recovery"])
            fresh = json.loads(cli(0, "audit", bundle, "--expect", expect, "--source", source, "--json"))
            self.assertTrue(fresh["approved"])
            self.assertEqual(fresh["status"], "AUDITED")
            self.assertEqual(fresh["bundle_sha256"], digest(bundle.read_bytes()))
            cli(1, "audit", bundle, "--expect", expect, "--source", bad)
            cli(1, "audit", bundle, "--expect", "reader17")
            single["source"] = bad.read_text()
            single["report"]["source_sha256"] = digest(bad.read_bytes())
            bundle.write_bytes(canonical(single) + b"\n")
            rejected = json.loads(cli(1, "audit", bundle, "--expect", expect, "--json"))
            self.assertFalse(rejected["approved"])
            self.assertIn("witness does not satisfy", rejected["reason"])
            if CHECKOUT:
                upstream = self.rows["upstream"].submission
                bundle.write_bytes(pack(upstream, self.reports["upstream"]))
                cli(0, "audit", bundle, "--expect", "qristal17", "--imports", self.imports)
                image = outside / "product.wasm"
                image.write_bytes(self.image)
                item = self.rows["image"].submission
                bundle.write_bytes(pack(item, self.reports["image"]))
                cli(0, "audit", bundle, "--expect", "product", "--artifact", image)
                image.write_bytes(self.image + b"\0")
                cli(1, "audit", bundle, "--expect", "product", "--artifact", image)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qristal", type=Path, help="checkout with pinned upstream Git objects")
    parser.add_argument("--report", type=Path, help="save all source-level reports")
    parser.add_argument("--individual", action="store_true", help="exercise fresh CLI processes")
    parser.add_argument("--companion", action="store_true",
                        help="write a .contracts.json file next to the plan report")
    args, rest = parser.parse_known_args()
    CHECKOUT, REPORT, INDIVIDUAL = args.qristal, args.report, args.individual
    if REPORT and args.companion:
        REPORT = REPORT.with_name(REPORT.name + ".contracts.json")
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
