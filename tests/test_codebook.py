"""Exercise the second typed module profile with and without the study data."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from codebook import CodebookGoal
from goals import CODEBOOK, OBSERVATION, Goal, canonical
from project_files import PROJECT, Project, ReadScope, Root, Selection
import project_packet as packet
from projects import Submission, _request, run
from replay import Review, ReviewError, Workspace, call, installation


def changed(project, name, old, new):
    sources = list(project.sources)
    i = project.order.index(name)
    if sources[i].count(old) != 1:
        raise ValueError(f"expected a single {old} in {name}")
    sources[i] = sources[i].replace(old, new)
    return replace(project, sources=tuple(sources))


def synthetic(width):
    # All octets as inputs. First rotate by one in a byte counter, then
    # emit the reflected binary code and up to six check bytes per symbol.
    def symbol(n):
        return bytes([(n ^ (n >> 1)) ^ check for check in range(width)])

    def chunks(data):
        stride = len(data) // 16
        return [data[i:i+stride].hex() for i in range(0, len(data), stride)]

    inputs = bytes(range(256))
    mapping = inputs[1:] + inputs[:1]
    code = b"".join(map(symbol, inputs))
    samples = b"".join(bytes([i]) + symbol(i) for i in mapping)
    obj = dict(format=CODEBOOK, width=width, epoch=2**32 - 1, mapping=chunks(mapping),
               codes=chunks(code), records=chunks(samples), mask="ff" * width,
               retained=symbol(0).hex(), project=255, answer=255)
    independent = CodebookGoal(obj)
    scope = ReadScope(("Counter", "Last"))
    selection = Selection("codebook", scope, (Root("Last", "tail", independent),))
    manifest = canonical(dict(format=PROJECT, modules=[dict(name="Counter", exports=["agrees"]),
                                                       dict(name="Last", exports=[])]))
    first = ["module Counter;", "import codebook;",
             f"contract next = encoding {width} at 4294967295;", "table data {"]
    for name, field in (("map", "mapping"), ("code", "codes"), ("read", "records")):
        first.extend(f"{name} {i} {word};" for i, word in enumerate(obj[field]))
    first.extend(["}", "claim agrees using certify(data);", "conclude agrees;"])
    second = ["module Last;", "import codebook;", "contract tail = unique 255 under 255 at 4294967295;",
              f"filter last mask {obj['mask']} value {obj['retained']} {{", "witness 255;", "}",
              "claim matched using borrow(Counter, agrees, last);",
              "compose decoded using recover(matched);", "conclude decoded;"]
    sources = tuple("\n".join(lines) + "\n" for lines in (first, second))
    project = Project.unpack(dict(manifest=manifest.decode(), sources=list(sources)), selection)
    return Submission(selection, project)


class Goals(unittest.TestCase):
    def test_exact_shape(self):
        good = synthetic(7).selected.roots[0].goal
        self.assertEqual(CodebookGoal.from_file(good.raw), good)
        self.assertEqual(good.expected["table"]["mapping"][0].to_bytes(16, "little"), bytes(range(1, 17)))
        self.assertEqual(good.expected["query"]["retained"], 0x06050403020100)
        with self.assertRaisesRegex(ValueError, "require project"):
            Goal.from_file(good.raw)
        for k, values in (("width", (0, True, 8, 256)), ("epoch", (-1, 2**32, False)),
                          ("answer", ("other", None, -1, 256, False, [])), ("project", (256, -1, True)),
                          ("format", ("entalith.observation/1", 1)), ("retained", ("FF" * 7, "ff", "gg" * 7)),
                          ("mask", ("00" * 7, 255, "FF" * 7, "0" * 15))):
            for v in values:
                with self.subTest(field=k, value=v), self.assertRaises(ValueError):
                    CodebookGoal(dict(good.description, **{k: v}))
        for key in ("codes", "mapping", "records"):
            parts = good.description[key]
            for v in (parts[:-1], parts * 2, 1, [2] * 16, [parts[0] + "00"] * 16):
                with self.subTest(field=key), self.assertRaises(ValueError):
                    CodebookGoal(dict(good.description, **{key: v}))
        for raw in (b'{"width":7,' + good.raw[1:], good.raw + b'[]', b'\xff', b" " * 65537):
            with self.assertRaises(ValueError):
                CodebookGoal.from_file(raw)

    def test_project_profile_precedes_field_decoding(self):
        # Both ordered and scoped selections identify the offending
        # question, even when its data describe a different valid profile.
        cases = (("literals", "observation", "Bank", OBSERVATION),
                 ("board", "codebook", "Alarm", CODEBOOK))
        for example, profile, first, schema in cases:
            with self.subTest(example=example), tempfile.TemporaryDirectory() as tmp:
                base = ROOT / "goals" / example
                path = Path(tmp) / "roots.json"
                spec = json.loads((base / path.name).read_bytes())
                path.write_bytes(canonical(dict(spec, profile=profile)))
                for leaf in (first + ".json", "reads.scope.json"):
                    if (base / leaf).exists():
                        (path.parent / leaf).write_bytes((base / leaf).read_bytes())
                with self.assertRaises(ValueError) as error:
                    Selection.read(path)
                self.assertEqual(str(error.exception),
                                 f"{first}.json expected goal format {schema} for the selected profile")

    def test_independent_decoders(self):
        goal = synthetic(2).selected.roots[0].goal
        reply = dict(canonical=goal.raw.decode(), target=goal.expected)
        goal.match(CODEBOOK, reply)
        reply["target"]["table"]["codes"][8] ^= 1
        with self.assertRaises(ReviewError):
            goal.match(CODEBOOK, reply)


class ProjectRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = Selection.read(ROOT / "goals/literals/roots.json")
        cls.project = Project.read(ROOT / "contracts/literals/project.json", cls.selected)
        cls.review = Review.load()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.ws = Workspace(cls.review, Path(tmp.name), installed=installation(None, cls.review))
        cls.item = Submission(cls.selected, cls.project)
        (cls.report, _), = run(cls.ws, [cls.item])
        cls.data = packet.pack(cls.selected, cls.project, cls.report)

    def test_four_roots(self):
        rows = {r["name"]: r for r in self.report["modules"]}
        self.assertEqual(self.report["roots"], ["Bank", "Exact", "BitOrder", "CaseLoss"])
        self.assertEqual(rows["Bank"]["edges"][0]["provider"], "Original")
        self.assertEqual(rows["Exact"]["edges"][0]["provider"], "Original")
        self.assertNotEqual(rows["Bank"]["type_sha256"], rows["BitOrder"]["type_sha256"])
        self.assertIsNone(rows["CaseLoss"]["target"]["query"]["answer"])
        self.assertEqual(rows["CaseLoss"]["report"]["used"][-1], "Entalith.Codebook.refute")
        self.assertTrue(all(set(r["report"]["axioms"]) <= {"propext", "Quot.sound"}
                            for r in rows.values()))
        for name in ("Original", "Reverse", "Fold"):
            fact, = rows[name]["exports"]
            self.assertEqual(set(fact), {"label", "theorem"})
            self.assertEqual(fact["label"], "correct")
        profile = self.review.profiles.select("codebook", CODEBOOK)
        with self.assertRaisesRegex(ValueError, "requires a project"):
            profile.driver()
        files = set(self.report["environment"]["files"])
        self.assertIn("library/codebook/Contract.lean", files)
        self.assertFalse(any(name.startswith(("library/binary/", "library/wasm/",
                                              "library/sampling/", "language/Affine")) for name in files))

    def test_uncached_audit_and_prior(self):
        embedded = packet.for_audit(self.data, self.review, self.selected, None)
        self.assertEqual(embedded, self.project)
        (audited, _), = run(self.ws, [Submission(self.selected, embedded)], share=False)
        self.assertEqual(packet.pack(self.selected, embedded, audited), self.data)
        (other, work), = run(self.ws, [replace(self.item, previous=self.data)])
        self.assertEqual(work["recipes"], [])
        self.assertEqual(other, self.report)

    def test_unsupported_judgment_before_publication(self):
        request = _request(self.item, {}, True, True)
        provider = dict(request, files=request["files"][:1])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requests.json"
            path.write_bytes(canonical([provider, request]))
            out = call([self.ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                        "--run", "tests/ProjectTypes.lean", path], ROOT, self.ws.env)
        isolated, graph = map(json.loads, out.splitlines())
        self.assertEqual(isolated["work"], dict(declarations=0, proofs=0, references=0,
                                                replayed=0, requested=0))
        first, *later = graph["modules"]
        self.assertEqual([first], isolated["modules"])
        self.assertEqual(first["report"]["code"], 3)
        self.assertIn("ground applications", first["report"]["reason"])
        self.assertEqual(first["exports"], [])
        self.assertIsNone(first["types"])
        self.assertEqual([r["report"]["code"] for r in later], [1, 1, 0, 0, 0, 0])
        for r in later[:2]:
            self.assertEqual(r["report"]["reason"], "missing checked export Original.correct")

    def test_no_proposal_language(self):
        # A submitted table is never a hint.
        row = self.report["modules"][0]
        proposal = dict(label="correct", recipe=row["report"]["model"]["target"])
        # The public reuse path must filter even a spurious recipe in a
        # prior report. The fresh result remains independent of that input.
        prior = packet.envelope(self.data)
        prior["report"]["modules"][0]["recipes"] = [proposal]
        changed = replace(self.item, previous=canonical(prior))
        (again, work), = run(self.ws, [changed])
        self.assertEqual(again, self.report)
        self.assertEqual(work["recipes"], [])

        # A malformed internal request still fails closed at the driver.
        request = _request(self.item, {row["name"]: [proposal]}, True, True)
        with self.assertRaisesRegex(RuntimeError, "takes no proposals"):
            self.ws.run_profile("codebook", CODEBOOK, [request], project=True)

    def test_other_encoders(self):
        cases = [synthetic(n) for n in range(1, 8)]
        for report, work in run(self.ws, cases):
            self.assertTrue(report["approved"], report.get("reason"))
            self.assertEqual(work["recipes"], [])
        with self.assertRaises(ReviewError):
            packet.for_audit(self.data, self.review, cases[0].selected, None)

    def test_readings_from_return_bytes(self):
        # Enumerate the original input indices directly from the returned
        # records. Move the observation across all seven byte positions.
        item = synthetic(7)
        root, = item.selected.roots
        spec = root.goal.description
        records = bytes.fromhex("".join(spec["records"]))
        cases = []
        probes = [(0, 0, 0), (0, 0, 1), (240, 32, 128), (240, 32, 255),
                  (128, 0, 128), (170, 42, 128), (255, 0, 255)]
        for pos, (bits, value, project) in enumerate(probes):
            mask, retained = bytearray(7), bytearray(7)
            mask[pos], retained[pos] = bits, (value ^ pos) & bits
            fits = [i for i in range(256) if records[i*8+1+pos] & bits == retained[pos]]
            first = fits[0]
            other = next((i for i in fits if (first & project) != (i & project)), None)
            for conflict in (False, True):
                answer = "conflict" if conflict else first & project
                goal = CodebookGoal(dict(spec, mask=mask.hex(), retained=retained.hex(),
                                         project=project, answer=answer))
                selected = replace(item.selected, roots=(replace(root, goal=goal),))
                outcome = "conflict" if conflict else f"unique {answer}"
                witness = f"{first} {fits[-1] if other is None else other}" if conflict else str(first)
                source = changed(item.project, "Last", "unique 255 under 255", f"{outcome} under {project}")
                source = changed(source, "Last", f"mask {spec['mask']} value {spec['retained']}",
                                 f"mask {mask.hex()} value {retained.hex()}")
                source = changed(source, "Last", "witness 255;", f"witness {witness};")
                if conflict:
                    source = changed(source, "Last", "recover(matched)", "refute(matched)")
                cases.append((Submission(selected, source), conflict == (other is not None)))
        results = run(self.ws, [item for item, _ in cases])
        for (item, valid), (report, _) in zip(cases, results, strict=True):
            with self.subTest(contract=item.project.sources[-1]):
                self.assertIs(report["approved"], valid)
                self.assertEqual(report["code"], 0 if valid else 1)
                if not valid:
                    self.assertEqual(report["first"]["module"], "Last")
                    with self.assertRaises(ReviewError):
                        packet.pack(item.selected, item.project, report)

    def test_invalid_or_unsupported_source(self):
        bad = [
            ("Counter", "map 0 ", "map 1 "), ("Counter", "read 15 ", "read 15 f"),
            ("Counter", "code 7 ", "code 7 G"), ("Counter", "encoding 1", "encoding 0"),
            ("Counter", "encoding 1", "encoding 8"), ("Counter", "certify(data)", "certify(other)"),
            ("Counter", "import codebook", "import affine"), ("Counter", "import codebook", "import wasm"),
            ("Last", "value 00", "value 00aa"), ("Last", "witness 255", "witness 256"),
            ("Last", "witness 255", "witness 255 1"), ("Last", "recover", "refute"),
            ("Last", "mask ff value 00", "mask 00 value 01"), ("Last", "agrees, last", "agrees, x"),
            ("Last", "claim matched", "bridge matched"), ("Last", "4294967295", "4294967296"),
        ]
        item = synthetic(1)
        submissions = [replace(item, project=changed(item.project, *e)) for e in bad]
        for edit, (report, _) in zip(bad, run(self.ws, submissions), strict=True):
            with self.subTest(edit=edit):
                self.assertFalse(report["approved"])
                self.assertEqual(report["first"]["module"], edit[0])
                self.assertTrue(all(not r["exports"] for r in report["modules"] if "failure" in r))

    def test_false_statements(self):
        edits = [
            ("Bank", "witness 66", "witness 10"),
            ("CaseLoss", "witness 66 98", "witness 66 66"),
            ("CaseLoss", "witness 66 98", "witness 66 74"),
            ("CaseLoss", "witness 66 98", "witness 66 10"),
            ("Bank", "under 224", "under 225"),
            ("Bank", "unique 64", "unique 96"),
            ("Bank", "mask fffff7", "mask ffffff"),
            ("Bank", "811", "812"),
            ("Original", "811", "812"),
            ("BitOrder", "Reverse, correct", "Original, correct"),
        ]
        for key, name in (("map", "mapping"), ("code", "codes"), ("read", "records")):
            chunk = self.selected.roots[0].goal.description[name][15]
            edits.append(("Original", key + " 15 " + chunk, key + " 15 " + chunk[:-1] +
                          format(int(chunk[-1], 16) ^ 1, "x")))
        submissions = [Submission(self.selected, changed(self.project, *e), self.data) for e in edits]
        for edit, (report, work) in zip(edits, run(self.ws, submissions), strict=True):
            with self.subTest(changed=edit[0], start=edit[1][:32]):
                self.assertFalse(report["approved"])
                self.assertEqual(report["code"], 1)
                self.assertEqual(work["recipes"], [])
                with self.assertRaises(ReviewError):
                    packet.pack(self.selected, self.project, report)
                if edit[1].startswith("witness"):
                    row = next(r["report"] for r in report["modules"] if r["name"] == edit[0])
                    self.assertEqual(row["line"], 6)
                    self.assertEqual(row["checked"], ["Conforms at 811, width 7"])
                    self.assertEqual(row["affected"], ["archive", "result", "bank"])
                if edit[0] == "Original":
                    original, bank, exact, *rest = report["modules"]
                    self.assertIn("failure", bank)
                    self.assertIn("failure", exact)
                    self.assertTrue(all("failure" not in r for r in rest))
                    if edit[1] == "811":
                        self.assertEqual(bank["failure"]["premise"], "Original.correct")
                        self.assertIn("declaration", bank["failure"])
                    else:
                        self.assertFalse(original["exports"])
                        self.assertIn("cause", bank["failure"])

    def test_wrong_matching_goal_and_source(self):
        # Matching files on both sides still need a true proposition.
        item = synthetic(1)
        (root,) = item.selected.roots

        def submitted(obj, old, new):
            goal = CodebookGoal(dict(root.goal.description, **obj))
            selected = replace(item.selected, roots=(replace(root, goal=goal),))
            return Submission(selected, changed(item.project, "Last", old, new))

        variants = [
            submitted({"answer": 254}, "unique 255", "unique 254"),
            submitted({"mask": "00"}, "mask ff", "mask 00"),
            submitted({"retained": "01"}, "value 00", "value 01"),
        ]
        # Make every codeword constant. A value outside the image has
        # no possible witness, even with a constant projection.
        altered = dict(root.goal.description)
        codes = ["00" * 16] * 16
        records = ["".join(f"{i:02x}00" for i in bytes.fromhex(row)) for row in altered["mapping"]]
        last = submitted(dict(codes=codes, records=records, retained="01", project=0, answer=0),
                         "unique 255 under 255", "unique 0 under 0")
        project = changed(last.project, "Last", "value 00", "value 01")
        for name, key, parts in (("code", "codes", codes), ("read", "records", records)):
            for i, part in enumerate(parts):
                project = changed(project, "Counter", f"{name} {i} {altered[key][i]}", f"{name} {i} {part}")
        variants.append(replace(last, project=project))
        for report, _ in run(self.ws, variants):
            self.assertFalse(report["approved"])
            self.assertEqual(report["first"]["module"], "Last")
            self.assertEqual(report["first"]["line"], 5)
            self.assertIn("incompatible witness", report["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
