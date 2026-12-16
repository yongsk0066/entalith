"""Replay the application boundary in a clean installation, without an editor."""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sampling_cases import CASES, ROOT, goal, image, source, suite
from analysis_cases import check_assembly, check_matrix, check_view
import search_oracle
import bands
from evidence import Packet, Snapshot, Submission, _finish, pack, run
from frontend import Analyzer, Prepared
from goals import Goal, canonical, decode
from replay import Review, ReviewError, Workspace, call, digest, installation

ENGINE = None
BAND_EDITS = ((19, 21), (20, 22), (20, 24), (19, 19))


def large_cases(ws):
    cases = list(suite())
    names = {c.name: c for c in cases}
    if len(names) != len(cases):
        raise ValueError("duplicate test name")
    reports = []
    for i in range(0, len(cases), 12):
        reports.extend(run(ws, [c.item for c in cases[i:i+12]]))
    print(f"{len(cases)} sampling replays", dict(Counter(r["status"] for r in reports)), flush=True)
    return names, dict(zip(names, reports, strict=True))


class Sampling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        review = cls.review = Review.load()
        tmp = tempfile.TemporaryDirectory(prefix="entalith-sampling-")
        cls.addClassCleanup(tmp.cleanup)
        cls.ws = Workspace(review, Path(tmp.name), installed=installation(None, review))
        cls.ws.stage("language.Main", main=True)
        cls._batch = None

    @classmethod
    def batch(cls):
        # A focused theorem replay needs no other contracts.
        if cls._batch is None:
            cls._batch = large_cases(cls.ws)
        return cls._batch

    @property
    def cases(self):
        return self.batch()[0]

    @property
    def reports(self):
        return self.batch()[1]

    def test_results(self):
        for name, c in self.cases.items():
            with self.subTest(case=name):
                r = self.reports[name]
                self.assertEqual(r["status"], c.status, r.get("reason"))
                self.assertEqual(len(r.get("typed" if c.item.check else "checked", [])), c.depth)
                self.assertIs(r["approved"], c.status == "ACCEPTED")
                self.assertIn(c.reason, r.get("reason", ""))
                checked = r.get("derivation", [])[:len(r.get("checked", []))]
                self.assertEqual("sampling" in r, any(s["rule"] == "calibrate" for s in checked))
                self.assertEqual(r["goal_sha256"], c.item.goal.identity)
                self.assertEqual(r["artifact_sha256"], digest(c.item.artifact))
                if "sampling" in r:
                    view = r["sampling"]
                    budget = c.item.goal.description["credits"]
                    self.assertEqual(view["budget"], budget)
                    if view["final"] is None:
                        self.assertEqual(view["route"], "direct")
                        self.assertIsNone(view["charges"])
                    else:
                        self.assertEqual(view["route"], "scheduled")
                        self.assertEqual(view["charges"], budget - view["final"]["credits"])
                        self.assertEqual(view["charges"], sum(
                            row["operation"] == "take" and "after" in row for row in view["records"]))
                if not r["approved"]:
                    with self.assertRaises(ValueError):
                        pack(c.item, r)
                    continue
                self.assertEqual(r["matched_image"], "goal SHA-256")
                self.assertEqual(set(r["axioms"]), {"propext", "Quot.sound"})
                self.assertIn("Entalith.Sampling.Contract", r["statement"])
                self.assertIn("Entalith.Sampling.link", r["dependencies"])
                self.assertNotIn("Entalith.Search.simulation", r["statement"])
                outside = ("PairReference.", "Producer.", "SampleTests.", "ContinuationStudy.")
                self.assertFalse(any(x.startswith(outside) for x in r["dependencies"]))
                self.assertEqual(r["model"]["target"], c.item.goal.expected)
                self.assertIsNotNone(Packet.read(self.review, c.item.goal, pack(c.item, r)))

    def test_exit(self):
        reports = self.reports
        for prop in ("goal_sha256", "statement", "goal", "artifact_sha256", "axioms"):
            self.assertEqual(reports["early"][prop], reports["complete"][prop])
            self.assertEqual(reports["early"][prop], reports["direct"][prop])
            self.assertEqual(reports["loose"][prop], reports["directed"][prop])
            self.assertEqual(reports["band-direct"][prop], reports["band-directed"][prop])
            self.assertEqual(reports["band-direct"][prop], reports["band-symmetric"][prop])
        for name in ("early", "complete"):
            self.assertIn("Entalith.Search.simulation", reports[name]["dependencies"])
            self.assertIn("Entalith.Sampling.cover", reports[name]["dependencies"])
        self.assertIn("bounds rule out inconsistent", reports["refuted"]["reason"])
        self.assertEqual(reports["refuted"]["checked"], reports["paused"]["checked"])
        self.assertEqual(reports["refuted"]["sampling"]["final"]["pending"], [[2, 3]])
        self.assertIn("over 1 candidate", reports["one"]["goal"])
        self.assertNotIn("1 candidates", reports["one"]["goal"])
        self.assertEqual(reports["direct"]["statement"], reports["zero-direct"]["statement"])
        self.assertNotEqual(reports["direct"]["goal_sha256"], reports["zero-direct"]["goal_sha256"])
        direct = reports["direct"]
        self.assertNotIn("Entalith.Search.simulation", direct["dependencies"])
        self.assertIn("Entalith.Sampling.exclude", direct["dependencies"])
        self.assertEqual(direct["sampling"]["records"], [])
        self.assertIsNone(direct["sampling"]["final"])
        self.assertNotEqual(reports["band-directed"]["goal_sha256"], reports["directed"]["goal_sha256"])
        for name in ("band-directed", "odd-empty"):
            self.assertIn("no even return", reports[name]["sampling"]["candidates"][2]["detail"])
        self.assertIn("admits an even return", reports["band-symmetric"]["sampling"]["candidates"][2]["detail"])
        for name, seen, todo, credits in [
            ("band-directed", [1], [[2]], 2), ("band-symmetric", [1], [[2, 3]], 2),
            ("odd-empty", [], [], 5),
            ("paused", [1], [[2, 3]], 3), ("early", [1], [[2]], 2),
            ("complete", [2, 1], [], 0), ("conflict", [3, 2, 1], [], 0),
            ("empty", [], [], 5), ("loose", [1], [[2, 3]], 2), ("directed", [1], [[2]], 2)
        ]:
            view = reports[name]["sampling"]
            end = view["final"]
            self.assertEqual((end["seen"], end["pending"], end["credits"]), (seen, todo, credits))
            self.assertEqual(end["upper"], seen + sum(todo, []))
            self.assertEqual(end["paused"], name == "paused")
            self.assertIsNone(end["lease"])
            self.assertEqual(end["credits"] + end["completed"] + end["cancelled"], 6)
            self.assertEqual(end["cancelled"], 0 if name in ("empty", "odd-empty") else 1)
            self.assertEqual(view["records"][-1]["after"], end)
        for name, line in [("paused", 18), ("loose", 21), ("stale", 25)]:
            self.assertEqual(reports[name]["span"]["line"], line)
            self.assertEqual(reports[name]["affected"], ["jobs", "path", "bounds", "decision", "answer"])
        stale = reports["stale"]["sampling"]
        self.assertEqual(stale["records"][-1]["before"], stale["final"])
        self.assertNotIn("after", stale["records"][-1])
        self.assertIn("expected 18, received 17", stale["records"][-1]["refusal"])
        self.assertEqual(len(reports["limit"]["sampling"]["records"]), 124)

    def test_validation(self):
        text = (ROOT / "docs/VALIDATION.md").read_text()
        page = text.split("## Sampling controls\n", 1)[1].split("\n## ", 1)[0]
        expected = []
        for name in ("complete", "early", "direct"):
            r = self.reports[name]
            expected.append(f"| [{name.capitalize()}](../contracts/sampling/{name}.ent) "
                            f"| {len(r['checked'])} | {len(r['statement']):,} | {len(r['dependencies']):,} "
                            f"| {', '.join(r['axioms'])} |")
        self.assertEqual([line for line in page.splitlines() if line.startswith("| [")], expected)

    def test_wire(self):
        for update in ({"epoch": True}, {"credits": -1}, {"epoch": 2**32}, {"unknown": []},
                       {"decision": {"unique": "0A"}}, {"decision": "unknown"},
                       {"abi": "wrong"}, {"image_sha256": "0"*65}, {"export": "memory"},
                       {"observed": [1, 1, 1]}, {"worlds": []}, {"worlds": goal().description["worlds"]*6}):
            with self.assertRaises(ValueError):
                Goal(dict(goal().description, **update))
        for key, value in [("id", "1"), ("byte", "000"), ("taps", [1]), ("ideal", [0, False]),
                           ("epoch", 17)]:
            obj = goal().description
            obj["worlds"][0][key] = value
            with self.assertRaises(ValueError):
                Goal(obj)
        for artifact, failure in [(None, ValueError), (b"x"*1025, ValueError), (b"!", ReviewError)]:
            with self.assertRaises(failure):
                Submission(goal(), source("early"), artifact).request(self.review)
        early = self.cases["early"].item
        snapshot = Snapshot.capture(self.review, early)
        payload = decode(snapshot.payload)
        report = self.reports["early"]
        payload["subject"]["sampling"]["input"]["target"]["budget"] += 1
        with self.assertRaisesRegex(ReviewError, "elaborated request"):
            _finish(self.ws, snapshot, {"input": payload, "report": report})
        for key, value in [("target", goal("wide").expected), ("packed_hex", "100")]:
            wrong = dict(report, model=dict(report["model"], **{key: value}))
            with self.assertRaises(ReviewError):
                _finish(self.ws, snapshot, {"input": decode(snapshot.payload), "report": wrong})

    def test_packet(self):
        item = self.cases["early"].item
        data = pack(item, self.reports["early"])

        def read(raw):
            return Packet.read(self.review, item.goal, raw)

        packet = read(data)
        fresh, = run(self.ws, [packet.item])
        self.assertEqual(packet.compare(fresh)["status"], "AUDITED")
        for key, value in [("source", source("complete")), ("artifact", image()[::-1])]:
            with self.assertRaises(ReviewError):
                Packet.read(self.review, item.goal, data, **{key: value})
        for other in [goal("wide"), Goal(dict(goal().description, credits=7))]:
            with self.assertRaises(ReviewError):
                Packet.read(self.review, other, data)
        for key, value in [("route", "direct"), ("budget", 7), ("charges", 0)]:
            obj = decode(data)
            obj["report"]["sampling"][key] = value
            with self.assertRaises(ReviewError):
                read(canonical(obj) + b"\n").compare(fresh)
        for key, value in [("credits", 3), ("seen", []), ("cancelled", True)]:
            obj = decode(data)
            obj["report"]["sampling"]["final"][key] = value
            with self.assertRaises(ReviewError):
                read(canonical(obj) + b"\n").compare(fresh)
        obj = decode(data)
        obj["source"] = self.cases["aba"].item.source
        tampered = read(canonical(obj) + b"\n")
        bad, = run(self.ws, [tampered.item])
        self.assertEqual(tampered.compare(bad)["status"], "REJECTED")

    def test_analysis(self):
        self.ws.stage("language.Service", main=True)

        async def compare():
            worker = Analyzer(Prepared(self.ws, []))
            try:
                matrix = Counter()
                examples = {name for name, *_ in CASES}
                for name, case in self.cases.items():
                    item = case.item
                    result = await worker.query(item.source, item.request(self.review))
                    r = self.reports[name]
                    matrix[result["state"], r["status"]] += 1
                    with self.subTest(name=name):
                        check_view(self, result)
                        check_assembly(self, result, r)
                        # A replay only reports the frontier after calibration.
                        if "sampling" in r:
                            self.assertEqual(canonical(result["sampling"]), canonical(r["sampling"]))
                        if name not in examples:
                            continue
                        self.assertEqual(result["state"], "assembled")
                        self.assertFalse(result["issues"])
                        events = result["events"]
                        rows = r["sampling"]["records"]
                        self.assertEqual(len(events), len(rows))
                        for i, (event, row) in enumerate(zip(events, rows, strict=True)):
                            self.assertEqual(event["index"], i)
                            self.assertEqual(event["span"], row["span"])
                            self.assertEqual(event["event"], row["event"])
                            self.assertEqual(event["applications"], ["path"])
                            self.assertIn("answer", event["affected"])
                print("sampling analysis/strict pairs", sorted(matrix.items()), flush=True)
                check_matrix(self, matrix, "Sampling analysis")
            finally:
                await worker.close()
        asyncio.run(compare())

    def lean(self, name, payload):
        ws = self.ws
        flags = [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true"]
        file = Path("tests", name + ".lean")
        (ws.work / "tests").mkdir(exist_ok=True)
        shutil.copyfile(ROOT / file, ws.work / file)
        (ws.work / "test.json").write_bytes(canonical(payload))
        return call([*flags, "--run", file, "test.json"], ws.work, ws.env)

    def test_target(self):
        ws = self.ws
        for file in map(Path, ["experiments/sampling/Reference.lean",
                               "experiments/sampling/Continuation.lean", "tests/Sampling.lean"]):
            (ws.work / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / file, ws.work / file)
            call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                  "-o", file.with_suffix(".olean"), file], ws.work, ws.env)
        targets = []

        reference = image()

        def request(obj, program=reference):
            return Goal(obj).request(self.review, "", program, check=False)

        def compare(obj, same=False, program=reference):
            targets.append([request(obj, program), same])

        q = goal().description
        compare(q, True)
        # The credit limit identifies a review policy. The statement about
        # the selected program and world table is independent of the proof route.
        compare(dict(q, credits=7), True)
        for update in ({"epoch": 18}, {"export": "other"}, {"observed": [19,20]}, {"observed": [20,21]},
                       {"decision": {"unique": "01"}}, {"decision": "conflict"}, {"decision": "inconsistent"},
                       {"worlds": q["worlds"][:2]}, {"worlds": q["worlds"][::-1]}):
            compare(dict(q, **update))
        for key, value in [("id", 4), ("byte", "11"), ("taps", [10, 10]), ("ideal", [36, 40])]:
            obj = goal().description
            obj["worlds"][1][key] = value
            compare(obj)
        for program in (reference[::-1], reference + b"\0"):
            compare(dict(q, image_sha256=digest(program)), program=program)
        questions = [request(dict(q, observed=list(band))) for band in BAND_EDITS]
        proof = self.lean("SamplingReplay", [targets, questions]).decode().strip()
        self.assertIn(f"{len(targets)} independent goals x 3 derivations, 15 test roots", proof)
        self.assertIn("2 generic repair roots", proof)
        self.assertIn("14 study roots, 4 endpoint checks", proof)
        print(proof, flush=True)

    def test_changed_bands(self):
        # Exercise the two authored routes against the same four changed questions.
        q, reference = goal().description, image()
        cases = [Submission(Goal(dict(q, observed=[lo, hi])),
                            source(route).replace("band 20 20", f"band {lo} {hi}"), reference)
                 for lo, hi in BAND_EDITS for route in ("early", "direct")]
        reports = run(self.ws, cases)
        self.assertEqual([r["status"] for r in reports], ["ACCEPTED"] * 4 + ["REJECTED"] * 4)
        identities = [r["goal_sha256"] for r in reports]
        self.assertEqual(identities[::2], identities[1::2])
        self.assertEqual(len(set(identities) | {goal().identity}), 5)
        for result, reason in zip(reports[4:], ["discarded candidate", "feasible rival",
                                               "outside the observed band", "inconsistent"], strict=True):
            self.assertIn(reason, result["reason"])

    def test_duplicate_resume(self):
        event = "  resume at 17;\n"
        early = source("early")
        self.assertEqual(early.count(event), 1)
        invalid = Submission(goal(), early.replace(event, event * 2), image())
        report, = run(self.ws, [invalid])
        self.assertEqual(report["status"], "REJECTED")
        view = report["sampling"]
        self.assertEqual(len(view["records"]), 9)
        self.assertIn("already running", view["records"][-1]["refusal"])
        self.assertEqual(view["records"][-1]["before"], view["final"])
        self.assertEqual(view["final"]["credits"], 3)
        self.assertEqual(view["final"]["pending"], [[2, 3]])

    def test_decisions(self):
        counts = search_oracle.decisions(lambda g: self.lean("Decisions", g))
        self.assertEqual(counts, (243, 1458, 1024))
        print("Frontiers, requests, completions", counts, flush=True)

    def test_transactions(self):
        counts = search_oracle.check(lambda g: self.lean("Transactions", g))
        self.assertEqual(counts, (96, 868, 192, 83136))
        print("States, commands, accepted, refused", counts, flush=True)

    def test_return_spacing(self):
        table = bands.scan(lambda g: self.lean("Bands", g), ENGINE)
        article = (ROOT / "experiments/sampling/README.md").read_text()
        self.assertEqual(article.count(table), 1)
        print("Return spacing, 512 observations x 2041 ideal sums x 2 screens", flush=True)

    def test_program_variants(self):
        if ENGINE is None:
            self.skipTest("supply --engine for the independent program variants")
        grid = decode((ENGINE / "variants.json").read_bytes())
        expected = grid.pop("expected")
        self.assertEqual((len(grid["rows"]), len(expected), len(grid["points"])), (2028, 2028, 11))
        self.assertEqual(sum(accepted for accepted, _ in expected), 1248)
        actual = self.lean("MaskedGrid", grid)
        for i, (row, line) in enumerate(zip(expected, actual.splitlines(), strict=True)):
            self.assertEqual(canonical(row), line, f"program variant {i}")
        print("Program variants, recognized, returns", (len(expected), 1248, len(expected)*11), flush=True)

    def test_real_build(self):
        if ENGINE is None:
            self.skipTest("supply --engine with the independent Rust builds")
        self.assertEqual(image(), (ENGINE / "pair_mean.wasm").read_bytes())
        for filename in ("floor.wasm", "swapped.wasm", "wrapped.wasm", "outside.wasm"):
            with self.subTest(program=filename):
                data = (ENGINE / filename).read_bytes()
                with self.assertRaises(ReviewError):
                    Submission(goal(), source("early"), data).request(self.review)
                different = Goal(dict(goal().description, image_sha256=digest(data)))
                check, verify = run(self.ws, [Submission(different, source("early"), data, b)
                                              for b in [True, False]])
                self.assertEqual(check["status"], "TYPED")
                self.assertFalse(check["approved"])
                if filename in ("swapped.wasm", "wrapped.wasm"):
                    self.assertEqual(verify["status"], "ACCEPTED")
                    self.assertTrue(verify["approved"])
                    self.assertIn("Entalith.Wasm.Masked.sound", verify["dependencies"])
                    self.assertEqual(verify["goal_sha256"], different.identity)
                    self.assertEqual(verify["artifact_sha256"], digest(data))
                else:
                    self.assertEqual(verify["status"], "REJECTED")
                    self.assertIn("decoded body", verify["reason"])
                    self.assertFalse(verify["checked"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", type=Path)
    args, rest = p.parse_known_args()
    ENGINE = args.engine
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
