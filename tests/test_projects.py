"""Public commands, evidence transfer, project capture and proposal boundaries."""
from __future__ import annotations

import copy
from dataclasses import replace
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import evidence
from goals import Goal, canonical, decode
from profiles import Registry
from project_files import MANIFEST_LIMIT, Project, ReadScope, Selection
import project_packet as packet
from project_report import finish
from projects import Submission, _request, run
from replay import PLAN_LIMIT, Review, ReviewError, Workspace, call, digest, installation


class Capture(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "author/project.json"
        self.goals = self.root / "reviewer/roots.json"
        shutil.copytree(ROOT / "contracts/board", self.source.parent)
        shutil.copytree(ROOT / "goals/board", self.goals.parent)
        self.selection = Selection.read(self.goals)
        self.read = lambda: Project.read(self.source, self.selection)
        self.original = self.read()

    def test_documented_project(self):
        page = (ROOT / "docs/PROJECTS.md").read_text()
        producer, imported = re.findall(r"^```ent\n(.*?)^```$", page, re.M | re.S)
        self.assertEqual(producer, self.original.sources[0])
        self.assertTrue(self.original.sources[1].endswith(imported))
        self.assertEqual(producer.splitlines()[13], "claim reading using infer(pair);")
        self.assertEqual(self.original.sources[1].splitlines()[12], imported.splitlines()[0])

    def test_author_cannot_select(self):
        m = decode(self.source.read_bytes())
        files = m["modules"]
        for bad in [dict(m, command="execute"), dict(m, roots=[]), dict(m, format="entalith.project/2"),
                    dict(m, modules=[*files, files[0]]), dict(m, modules=files[::-1]),
                    dict(m, modules=[dict(files[0], name="../Board"), *files[1:]]),
                    dict(m, modules=[dict(files[0], exports=["a", "a"]), *files[1:]]),
                    dict(m, modules=[dict(files[0], exports=[f"x{i}" for i in range(9)]), *files[1:]])]:
            self.source.write_bytes(canonical(bad))
            with self.subTest(spec=bad), self.assertRaises((ValueError, ReviewError)):
                self.read()
        for bad in [b'{"modules":[],"modules":[]}', b" " * (MANIFEST_LIMIT+1), b"\xff"]:
            self.source.write_bytes(bad)
            with self.assertRaises(ValueError):
                self.read()

    def test_independent_roots(self):
        s = decode(self.goals.read_bytes())
        roots = s["roots"]
        for bad in [dict(s, profile="language.Main"), dict(s, profile=False),
                    dict(s, modules=["Board", "BOARD"]), dict(s, modules=["../Board"]),
                    dict(s, modules=["a"*65]), dict(s, roots=[]), dict(s, roots=roots*2),
                    dict(s, roots=[dict(roots[0], module="Missing")]),
                    dict(s, roots=[dict(roots[0], contract="alarm.ok")]),
                    dict(s, roots=[dict(roots[0], file="provider.json")])]:
            self.goals.write_bytes(canonical(bad))
            with self.subTest(selection=bad), self.assertRaises(ValueError):
                Selection.read(self.goals)
        self.goals.write_bytes(canonical(s))
        goal = self.goals.with_name("Alarm.json")
        goal.write_bytes((ROOT / "goals/session.json").read_bytes())
        with self.assertRaises(ValueError):
            Selection.read(self.goals)
        goal.unlink()
        with self.assertRaises(FileNotFoundError):
            Selection.read(self.goals)

    def test_explicit_scope(self):
        path = self.goals.with_name("scoped.json")
        permission = path.with_name("reads.scope.json")
        selected = Selection.read(path)
        self.assertEqual(selected.roots, self.selection.roots)
        self.assertEqual(selected.questions(), self.selection.questions())
        self.assertNotEqual(selected.identity, self.selection.identity)
        self.assertEqual(Project.read(self.source, selected), self.original)
        modules = list(selected.scope.modules)
        permission.write_bytes(canonical(dict(format="entalith.reads/1", modules=modules[::-1])))
        self.assertEqual(Selection.read(path), selected)
        for names in [[], modules + ["clock"], modules + ["Clock"], modules + ["*.ent"],
                      modules + ["../Hidden"], modules + ["Z" * 65], modules + [None],
                      modules + [f"X{i}" for i in range(12)], modules[1:]]:
            permission.write_bytes(canonical(dict(format="entalith.reads/1", modules=names)))
            with self.subTest(names=names), self.assertRaises(ValueError):
                Selection.read(path)
        grant = dict(format="entalith.reads/1", modules=list(self.original.order))
        for value in [dict(grant, format="entalith.reads/2"), dict(grant, file="alt"),
                      dict(grant, roots=["Clock"])]:
            permission.write_bytes(canonical(value))
            with self.assertRaises(ValueError):
                Selection.read(path)
        permission.write_bytes(canonical(grant))
        supplied = decode(path.read_bytes())
        for value in [dict(supplied, scope=grant), dict(supplied, modules=modules),
                      dict(supplied, format="entalith.roots/1")]:
            path.write_bytes(canonical(value))
            with self.assertRaises(ValueError):
                Selection.read(path)
        path.write_bytes(canonical(supplied))
        permission.unlink()
        with self.assertRaises(FileNotFoundError):
            Selection.read(path)
        permission.symlink_to(self.goals)
        with self.assertRaises(OSError):
            Selection.read(path)
        self.assertEqual(Selection.read(self.goals), self.selection)

    def test_scope_in_embedded_project(self):
        selected = Selection.read(self.goals.with_name("scoped.json"))
        payload = self.original.description()
        manifest = decode(self.original.manifest)
        rows = manifest["modules"]
        for changed in (rows[:-1], rows + [rows[0]], [dict(rows[0], name="Extra"), *rows[1:]]):
            data = canonical(dict(manifest, modules=changed)).decode()
            with self.assertRaises(ReviewError):
                Project.unpack(dict(payload, manifest=data), selected)
        # Missing an authorized root is fatal even for a direct submission.
        missing = replace(self.original, order=self.original.order[:-1])
        with self.assertRaisesRegex(ReviewError, "omits selected root"):
            _request(Submission(selected, missing), {}, True, True)

    def test_capture_files(self):
        for path, operation in [(self.source.with_name("Service.ent"), self.read),
                                (self.goals.with_name("Alarm.json"), lambda: Selection.read(self.goals)),
                                (self.source, self.read), (self.goals, lambda: Selection.read(self.goals))]:
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                operation()
            path.symlink_to(ROOT / "contracts/board/Service.ent")
            with self.assertRaises(OSError):
                operation()
            path.unlink()
            os.mkfifo(path)
            with self.assertRaisesRegex(ValueError, "regular file"):
                operation()
            path.unlink()
            path.write_bytes(b" " * 65537)
            with self.assertRaisesRegex(ValueError, "exceeds"):
                operation()
            original = ROOT / ("contracts" if path.parent == self.source.parent else "goals") / "board"
            shutil.copyfile(original / path.name, path)
        self.assertEqual(self.original, self.read())

    def test_embedded_and_snapshot(self):
        self.source.with_name("Board.ent").write_bytes(b"\xff")
        with self.assertRaises(ValueError):
            self.read()
        p = self.original.description()
        self.assertEqual(Project.unpack(p, self.selection), self.original)
        for bad in [dict(p, path="Board.ent"), dict(p, sources=[]),
                    dict(p, sources=[True] * 4), dict(p, sources=["a"*(PLAN_LIMIT+1)] * 4),
                    dict(p, sources=["é"] * 4), dict(p, manifest=False)]:
            with self.assertRaises(ValueError):
                Project.unpack(bad, self.selection)

    def cli(self, code, *args, stdin=None, executable=ROOT / "bin/entalith"):
        p = subprocess.run([executable, *args, "--json"], cwd=self.root, timeout=360,
                           capture_output=True, input=stdin)
        self.assertEqual(p.returncode, code, (p.stderr, p.stdout[:450]))
        self.assertNotIn(b"Traceback", p.stderr)
        return [json.loads(line) for line in p.stdout.splitlines()]

    def test_command_boundary(self):
        project = ["project", self.source, "--expect", self.goals]
        for args in [project[0:2], [*project, "--imports", self.root],
                     [*project, "--source", self.source], [*project, "--artifact", self.source],
                     ["audit-project", self.source, "--expect", self.goals, "--reuse", self.source],
                     ["verify", self.source, "--expect", self.goals, "--reuse", self.source]]:
            self.cli(3, *args)
        self.cli(3, *project, "--bundle", self.source)
        self.assertEqual(self.original, self.read())
        self.source.with_name("Board.ent").unlink()
        fail, = self.cli(3, *project, "--bundle", "failed.vproof")
        self.assertFalse(fail["approved"])
        self.assertFalse((self.root / "failed.vproof").exists())
        self.assertIn("Board.ent", fail["reason"])
        self.assertEqual(fail["selection_sha256"], self.selection.identity)
        self.assertEqual(fail["manifest_sha256"], digest(self.original.manifest))
        self.assertNotIn("project_sha256", fail)

    def test_refusal_context(self):
        packet_path = self.root / "unreadable.vproof"
        args = ["audit-project", packet_path, "--expect", self.goals]
        reuse = ["project", self.source, "--expect", self.goals, "--reuse", packet_path]
        review = Review.load()
        for make, why in [(lambda: packet_path.symlink_to(self.source), "symbolic link"),
                          (lambda: os.mkfifo(packet_path), "regular file")]:
            make()
            for request in (args, reuse):
                denial, = self.cli(3, *request)
                self.assertIn(packet_path.name, denial["reason"])
                self.assertIn(why, denial["reason"])
                self.assertNotIn("bundle_sha256", denial)
                self.assertNotIn("reuse_sha256", denial)
            packet_path.unlink()
        packet_path.write_bytes(b"not a packet")
        for request, key in [([*args, "--source", self.source], "bundle"), (reuse, "reuse")]:
            reply, = self.cli(3, *request)
            self.assertFalse(reply["approved"])
            self.assertEqual(reply[f"{key}_sha256"], digest(packet_path.read_bytes()))
            self.assertEqual(reply["review_sha256"], review.identity)
            self.assertEqual(reply["lean"], review.lock["lean_commit"])
            self.assertEqual(reply["selection_sha256"], self.selection.identity)
            self.assertEqual(reply["project_sha256"], self.original.identity)
        src = self.source.with_name("Alarm.ent")
        src.write_bytes(b"-- \xff")
        bad, = self.cli(3, "project", self.source, "--expect", self.goals)
        self.assertIn("Alarm.ent", bad["reason"])
        self.assertIn("offset 3", bad["reason"])
        self.assertEqual(bad["sources_sha256"][1], digest(src.read_bytes()))
        self.assertNotIn("project_sha256", bad)

    def test_scoped_handoff(self):
        path = self.goals.with_name("scoped.json")
        scope = self.goals.with_name("reads.scope.json")
        grant = decode(scope.read_bytes())
        issuer = self.root / "board.vproof"
        args = ["project", self.source, "--expect", path, "--bundle", issuer]
        accepted, = self.cli(0, *args)
        selected = Selection.read(path)
        self.assertEqual(accepted["selection_sha256"], selected.identity)
        self.assertEqual(accepted["roots_sha256"], digest(canonical(self.selection.questions())))
        self.assertEqual(accepted["reads_sha256"], digest(canonical(selected.scope.description())))
        audit = ["audit-project", issuer, "--expect", path]
        grant["modules"].reverse()
        scope.write_bytes(canonical(grant))
        checked, = self.cli(0, *audit, "--source", self.source)
        self.assertEqual(checked["status"], "AUDITED")
        self.assertEqual(checked["bundle_sha256"], accepted["bundle_sha256"])
        for key in ("roots_sha256", "reads_sha256", "selection_sha256", "modules"):
            self.assertEqual(checked[key], accepted[key])
        split = ROOT / "contracts/split/project.json"
        changed, = self.cli(0, "project", split, "--expect", path, "--reuse", issuer)
        self.assertEqual(changed["selection_sha256"], accepted["selection_sha256"])
        self.assertNotEqual(changed["project_sha256"], accepted["project_sha256"])
        self.assertIn("Clock", [m["name"] for m in changed["modules"]])
        self.cli(1, *audit, "--source", split)
        self.cli(1, "audit-project", issuer, "--expect", self.goals)
        grant["modules"].remove("Clock")
        scope.write_bytes(canonical(grant))
        self.cli(1, *audit)
        # Even if the helper is absent, refuse based on the grant before
        # reporting missing files or attempting to use an older proposal.
        grant["modules"].remove("Board")
        scope.write_bytes(canonical(grant))
        self.source.with_name("Board.ent").unlink()
        failed = self.root / "unexpected.vproof"
        refusal, = self.cli(1, *args[:-1], failed, "--reuse", issuer)
        self.assertIn("outside the independent read scope", refusal["reason"])
        self.assertNotIn("sources_sha256", refusal)
        self.assertFalse(failed.exists())

    def test_handoff(self):
        # A project and a standalone contract can share a session. Each
        # still gets its own source capture, selected imports and decision.
        one = dict(project=str(self.source), expect=str(self.goals))
        issuer = self.root / "first.vproof"
        target = self.root / "received.vproof"
        alternate = self.root / "altered"
        shutil.copytree(self.source.parent, alternate)
        src = alternate / "Board.ent"
        src.write_text(src.read_text().replace("1111 xor", "1110 xor"))
        commands = [dict(one, bundle=str(issuer)), dict(one, reuse=str(self.goals)),
                    dict(one, source="bad"), dict(one, project=str(alternate / self.source.name),
                                                  reuse=str(issuer), bundle="unissued.vproof"),
                    dict(source=str(ROOT / "contracts/parity.ent"), expect=str(ROOT / "goals/parity.json")),
                    dict(one, reuse=str(issuer), bundle=str(target))]
        stream = b"".join(canonical(command) + b"\n" for command in commands)
        replies = self.cli(3, "session", stdin=stream)
        self.assertEqual([r["sequence"] for r in replies], list(range(1, 7)))
        self.assertEqual([r["report"]["code"] for r in replies], [0, 3, 3, 2, 0, 0])
        self.assertTrue(all(not r["closed"] for r in replies))
        a, _, _, denied, single, b = replies
        self.assertEqual(a["report"], b["report"])
        self.assertEqual(a["build"]["compiled"], b["build"]["restored"])
        self.assertEqual(b["build"]["compiled"], [])
        self.assertEqual(single["build"]["driver"], "language.ObservationMain")
        self.assertEqual(b["work"]["recipes"], ["Board.reading", "Pulse.tick"])
        counts = b["work"]["kernel"]
        self.assertEqual(counts["references"], 2)
        self.assertEqual(counts["replayed"], counts["declarations"])
        self.assertEqual(counts["requested"], sum(
            len(m["report"]["dependencies"]) for m in b["report"]["modules"]))
        self.assertLess(counts["replayed"], counts["requested"])
        self.assertEqual(denied["report"]["first"]["module"], "Board")
        for name, row in zip(["Alarm", "Service"], denied["report"]["modules"][1:3], strict=True):
            self.assertEqual(row["name"], name)
            self.assertEqual(row["failure"]["cause"], denied["report"]["first"])
        self.assertFalse((self.root / "unissued.vproof").exists())
        self.assertEqual(issuer.read_bytes(), target.read_bytes())
        issuer.unlink()
        shutil.rmtree(self.source.parent)
        # A separate installation, no issuer files, no arbitrary project
        # code, no previous handoff and no build products.
        review = Review.load()
        install = self.root / "recipient"
        for name in [*review.sources, "review/inputs.toml"]:
            dest = install / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, dest)
        # Questions have a canonical identity even if independently obtained
        # files use a different key order and presentation. Source does not.
        for goal in self.goals.parent.glob("*.json"):
            goal.write_bytes(canonical(decode(goal.read_bytes())))
        altered = self.root / "manifest"
        shutil.copytree(ROOT / "contracts/board", altered)
        manifest = altered / "project.json"
        manifest.write_bytes(canonical(decode(manifest.read_bytes())))
        self.assertNotEqual(manifest.read_bytes(), self.original.manifest)
        auditor = install / "bin/entalith"
        args = ["audit-project", target, "--expect", self.goals]
        audited, = self.cli(0, *args, executable=auditor)
        self.assertEqual(audited["status"], "AUDITED")
        self.assertEqual(audited["work"], dict(kernel=None, recipes=[]))
        self.assertEqual(audited["modules"], a["report"]["modules"])
        self.assertEqual(audited["bundle_sha256"], a["report"]["bundle_sha256"])
        self.cli(1, *args, "--source", manifest, executable=auditor)
        self.cli(1, *args, "--source", alternate / self.source.name, executable=auditor)
        contents = packet.envelope(target.read_bytes())
        contents["report"]["modules"][1]["edges"] = []
        target.write_bytes(canonical(contents) + b"\n")
        rejected, = self.cli(1, *args, executable=auditor)
        self.assertIn("canonical fresh replay", rejected["reason"])
        for key in ("review_sha256", "selection_sha256", "project_sha256", "policy", "lean"):
            self.assertEqual(rejected[key], audited[key])
        self.assertEqual(rejected["bundle_sha256"], digest(target.read_bytes()))


class Proposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = Selection.read(ROOT / "goals/board/roots.json")
        cls.project = Project.read(ROOT / "contracts/board/project.json", cls.selected)
        cls.review = Review.load()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.ws = Workspace(cls.review, Path(tmp.name), installed=installation(None, cls.review))
        cls.item = Submission(cls.selected, cls.project)
        (cls.report, _), = run(cls.ws, [cls.item])
        cls.data = packet.pack(cls.selected, cls.project, cls.report)
        cls.scope = cls.report["environment"]

    def test_profile_selection(self):
        selected = self.review.profiles
        schema = self.selected.roots[0].goal.description["format"]
        profile = selected.select("observation", schema)
        self.assertEqual(profile.driver(project=True), self.scope["driver"])
        for name, version in (("spare", "study.nibble/1"), ("language.ProjectMain", schema),
                              ("wasm", schema), ("observation", "entalith.observation/2")):
            with self.assertRaisesRegex(ValueError, "unregistered"):
                self.ws.run_profile(name, version, [], project=True)
        with self.assertRaisesRegex(ValueError, "does not support projects"):
            self.ws.run_profile("wasm", "entalith.wasm/1", [], project=True)
        # Even a reviewed edit selecting an existing module or constant
        # must agree with the library and judgment used in the driver.
        for edit in (dict(library="library.binary.Observation"), dict(goal="Entalith.Observation.Raw")):
            drift = replace(profile, **edit)
            review = replace(self.review, profiles=Registry((drift,)))
            with patch.object(self.ws, "review", review):
                with self.assertRaisesRegex(ReviewError, "driver library or judgment"):
                    run(self.ws, [self.item])

    def test_registry(self):
        key = "review/profiles.toml"
        data = self.review.sources[key]
        self.assertEqual(self.review.profiles, Registry.read(self.review.sources))
        path = ROOT / "goals/board/roots.json"
        entry = self.review.profiles.select("observation", self.selected.schema)
        for profile, reason in [(replace(entry, project=None), "unsupported project profile"),
                                (replace(entry, schema="unknown.test/1"), "unsupported project goal schema")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                Selection.read(path, replace(self.review, profiles=Registry((profile,))))
        for invalid in (b"", data + b'root = "user"\n', data + data,
                        data.replace(b"entalith.wasm/1", b"entalith.observation/1"),
                        data.replace(b"library.binary.View", b"../library.View"),
                        data.replace(b"language.ProjectMain", b"language.Absent"),
                        data.replace(b"verifier =", b"verifier = [] #"),
                        data.replace(b"goal =", b"removed =")):
            with self.subTest(registry=invalid[:36]), self.assertRaises(ValueError):
                Registry.read(self.review.sources | {key: invalid})

    def test_standalone(self):
        goal = self.selected.roots[0].goal
        alarm = self.project.sources[1]
        local = alarm.replace("borrow(Board, reading, pair)", "infer(pair)")
        ambiguous = copy.deepcopy(goal.description)
        ambiguous["branches"][0]["project"][0] = "1110"
        items = [evidence.Submission(goal, alarm), evidence.Submission(goal, local),
                 evidence.Submission(Goal(ambiguous), local.replace("project 1111", "project 1110"))]
        reports = evidence.run(self.ws, items)
        self.assertEqual(reports, evidence.run(self.ws, items, aggregate=True))
        needs, proof, pending = reports
        self.assertEqual(needs["code"], 3)
        self.assertIn("borrow needs the project context", needs["reason"])
        self.assertEqual(pending["status"], "OPEN")
        self.assertIn("projection row 0 is not determined", pending["reason"])
        self.assertTrue(proof["approved"])
        cert, = proof["model"]["certificates"]
        self.assertEqual((cert["stage"], cert["input"], cert["mix"], cert["value"]),
                         ("projection", 2, [3, 2], 3))
        self.assertEqual(proof["checked"], self.report["modules"][1]["report"]["checked"])
        data = evidence.pack(items[1], proof)
        self.assertEqual(decode(data)["format"], "entalith.proof/1")
        packet1 = evidence.Packet.read(self.review, goal, data, source=local)
        fresh, = evidence.run(self.ws, [packet1.item])
        self.assertEqual(packet1.compare(fresh)["status"], "AUDITED")

    def test_checked_graph_without_observations(self):
        out = call([self.ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                    "--run", "tests/Graph.lean"], ROOT, self.ws.env)
        self.assertEqual(out.decode().splitlines(), [
            "atomic publication replayed under strict policy",
            "graph share=false intern=false passed", "graph share=true intern=false passed",
            "graph share=true intern=true passed"])

    def test_local_diagnostics(self):
        alarm = self.project.sources[1]
        bodies = ["-- comment\n\n" + alarm.replace("module Alarm;", "module Other;"),
                  alarm.split("bridge signal")[0],
                  alarm.replace("bridge signal", "claim again using borrow(Board, reading, pair);\nbridge signal"),
                  alarm.replace("reading, pair", "reading, wrong")]
        cases = []
        for changed in bodies:
            sources = list(self.project.sources)
            sources[1] = changed
            cases.append(Submission(self.selected, replace(self.project, sources=tuple(sources))))
        results = run(self.ws, cases)
        for (result, _), message in zip(results, ["expected module", "missing conclusion",
                                                 "duplicate evidence", "unknown branch"], strict=True):
            first = result["first"]
            self.assertEqual(first["module"], "Alarm")
            self.assertIn(message, first["reason"])
            self.assertFalse(first.keys() & {"premise", "cause", "declaration"})
        self.assertEqual(results[0][0]["first"]["span"], dict(line=3, column=8, end_column=13))

    def test_typed_reply(self):
        request = _request(self.item, {}, True, True)
        reply, = self.ws.run_profile(self.scope["profile"], self.scope["schema"], [request], project=True)

        def read(message):
            return finish(self.review, self.selected, self.project, self.scope, request, message)

        self.assertEqual(read(copy.deepcopy(reply)), self.report)
        group, *users = self.report["modules"]
        raw = group["report"]["derivation"][0]["type_sha256"]
        for user in users[:2]:
            self.assertEqual(user["report"]["derivation"][0]["type_sha256"], raw)
            self.assertEqual(user["type_sha256"], user["report"]["derivation"][-1]["type_sha256"])
        self.assertNotEqual(users[0]["type_sha256"], users[1]["type_sha256"])
        for case, message in [("root", "final judgment"), ("link", "changed imported"),
                              ("order", "judgment order"), ("shape", "invalid ground")]:
            bad = copy.deepcopy(reply)
            types = bad["modules"][1]["types"]
            if case == "root":
                types[0] = reply["modules"][0]["types"][0]
            elif case == "link":
                types[1][0][1] = reply["modules"][3]["types"][1][0][1]
            elif case == "order":
                types[1].reverse()
            else:
                types[1][0][1] = ["Nat", False]
            with self.subTest(case=case), self.assertRaisesRegex(ReviewError, message):
                read(bad)

    def test_authority(self):
        for key, val in {"policy": "different", "review_sha256": "", "lean": 12}.items():
            p = packet.envelope(self.data)
            p["report"][key] = val
            with self.assertRaisesRegex(ReviewError, "different review"):
                packet.for_audit(canonical(p), self.review, self.selected, None)
        for data in [b"{" + b'"format":"entalith.proof/2",' + self.data[1:],
                     self.data.replace(b"entalith.proof/2", b"entalith.proof/1"), self.data + b"{}",
                     b" " * (packet.LIMIT + 1)]:
            with self.assertRaises(ValueError):
                packet.envelope(data)
        # The original packet cannot authorize a dropped or rearranged root.
        smaller = replace(self.selected, roots=self.selected.roots[:1])
        with self.assertRaisesRegex(ReviewError, "independent root"):
            packet.for_audit(self.data, self.review, smaller, None)
        (report, _), = run(self.ws, [Submission(smaller, self.project)])
        self.assertEqual(report["code"], 3)
        self.assertIn("unreachable module", report["reason"])

    @staticmethod
    def graph(selection, bodies, exports):
        files = [dict(name=name, exports=labels) for name, labels in
                 zip(selection.scope.modules, exports, strict=True)]
        manifest = canonical(dict(format="entalith.project/1", modules=files))
        value = dict(manifest=manifest.decode("ascii"), sources=bodies)
        return Submission(selection, Project.unpack(value, selection))

    def test_projection_group(self):
        project = Project.read(ROOT / "contracts/group/project.json", self.selected)
        item = Submission(self.selected, project)
        (base, work), = run(self.ws, [item])
        self.assertTrue(base["approved"])
        self.assertEqual(work["kernel"]["references"], 3)
        group, *users = base["modules"]
        self.assertEqual(group["report"]["checked"],
                         ["Raw pair = 11 at 42", "Raw clock = 1 at 6", "All reading, heartbeat"])
        self.assertEqual(group["report"]["derivation"][-1]["theorem"], "And.intro")
        self.assertEqual([r["goal_sha256"] for r in users], [r.goal.identity for r in self.selected.roots])
        self.assertEqual([r["report"]["checked"] for r in users],
                         [r["report"]["checked"] for r in self.report["modules"][1:]])
        data = packet.pack(self.selected, project, base)
        restored = packet.for_audit(data, self.review, self.selected, None)
        (fresh, _), = run(self.ws, [Submission(self.selected, restored)], share=False)
        self.assertEqual(packet.pack(self.selected, restored, fresh), data)
        with self.assertRaisesRegex(ReviewError, "supplied project"):
            packet.for_audit(data, self.review, self.selected, self.project)

        provider, *consumers = project.sources
        normal = ["reading", "heartbeat"]

        def change(text, labels=normal):
            changed = self.graph(self.selected, [text, *consumers], [labels, [], [], []])
            return replace(changed, previous=data)

        root = replace(self.selected.roots[0], module="Board", contract="measurements")
        selected = replace(self.selected, roots=(root, *self.selected.roots))
        tests = [
            (change(provider, ["reading"]), "unpublished claim"),
            (change(provider, [*normal, "missing"]), "missing export"),
            (change(provider.split("claim heartbeat")[0]), "needs a claim"),
            (change(provider + "conclude heartbeat;\n"), "concludes all"),
            (change(provider.replace("at 6 {", "{")), "at epoch"),
            (change(provider.replace("id 20 inputs 2 at 6", "id 3 inputs 2 at 42")), "duplicate branch"),
            (change(provider.replace("project 11 xor 0;", "project 11 xor 0;\n  observe 1 xor 0;")),
             "after the project rows"),
            (change(provider.replace("infer(clock)", "infer(pair)")), "duplicate evidence"),
            (change(provider.replace("project 11 xor 0;", "project 10 xor 0;")), "is not determined"),
            (Submission(selected, project), "cannot replace a selected root"),
        ]
        replies = run(self.ws, [q for q, _ in tests])
        for (_, message), (reply, _) in zip(tests, replies, strict=True):
            self.assertEqual(reply["first"]["module"], "Board")
            self.assertIn(message, reply["reason"])
            self.assertEqual(reply["modules"][0]["exports"], [])
            for user in reply["modules"][1:]:
                self.assertEqual(user["failure"]["cause"], reply["first"])
        (moved, _), (reordered, hints) = run(self.ws, [
            change(provider.replace("at 6 {", "at 7 {")), change(provider, normal[::-1])])
        self.assertEqual(moved["first"]["module"], "Pulse")
        self.assertEqual(moved["first"]["premise"], "Board.heartbeat")
        self.assertIn("epoch 7, requested 6", moved["reason"])
        self.assertTrue(reordered["approved"])
        self.assertEqual(reordered["modules"][0]["statement_sha256"], group["statement_sha256"])
        self.assertEqual([e["label"] for e in reordered["modules"][0]["exports"]], normal[::-1])
        self.assertEqual(hints["recipes"], ["Board.reading", "Board.heartbeat"])

    def test_group_size(self):
        selected = replace(self.selected, scope=ReadScope(("Board", "Alarm")), roots=self.selected.roots[:1])
        provider, alarm = self.project.sources[:2]
        head = provider.split("contract")[0] + "contract readings = projections;\n"
        first = "branch pair id 3 inputs 4 at 42 {" + provider.split("{", 1)[1].split("  observe")[0] + "}\n"
        claim = "claim reading using infer(pair);\n"
        groups = []
        for count in (1, 8, 9):
            rest = range(1, count)
            branches = "".join(f"branch b{i} id 3 inputs 1 at {i} {{\n"
                               "  equation 1 = 1;\n  project 1 xor 0;\n}\n" for i in rest)
            claims = "".join(f"claim p{i} using infer(b{i});\n" for i in rest)
            labels = ["reading", *[f"p{i}" for i in rest]][:8]
            groups.append(self.graph(selected, [head + first + branches + claim + claims, alarm], [labels, []]))
        results = run(self.ws, groups)
        for (reply, _), (cold, _) in zip(results, run(self.ws, groups, share=False), strict=True):
            self.assertEqual(canonical(reply), canonical(cold))
        for (reply, _), n in zip(results[:2], [1, 8], strict=True):
            self.assertTrue(reply["approved"])
            module = reply["modules"][0]
            self.assertEqual(len(module["exports"]), n)
            self.assertEqual(len(module["report"]["checked"]), n + (n > 1))
        self.assertEqual(results[2][0]["code"], 3)
        self.assertIn("one to eight", results[2][0]["reason"])

    def test_maximum_chain(self):
        # A long backward chain must survive inlining, then give a trace
        # all the way to the first break. No failed export survives.
        names = ("Board", *(f"Relay{i}" for i in range(14)), "Alarm")
        chosen = replace(self.selected, scope=ReadScope(names), roots=self.selected.roots[:1])
        board, alarm = self.project.sources[:2]
        bodies = [board]
        for i, name in enumerate(names[1:]):
            origin, fact = names[i], ("flags" if i else "reading")
            bodies.append(alarm.replace("module Alarm;", f"module {name};").replace(
                "Board, reading,", f"{origin}, {fact},"))
        exports = [["reading"], *[["flags"] for _ in range(14)], []]
        item = self.graph(chosen, bodies, exports)
        (result, work), = run(self.ws, [item])
        self.assertTrue(result["approved"])
        self.assertGreaterEqual(work["kernel"]["references"], len(names)-1)
        sealed = packet.pack(chosen, item.project, result)
        (fresh, _), = run(self.ws, [item], share=False)
        self.assertEqual(sealed, packet.pack(chosen, item.project, fresh))
        bodies[0] = board.replace("project 1111", "project 1110")
        invalid = replace(self.graph(chosen, bodies, exports), previous=sealed)
        (failed, _), = run(self.ws, [invalid])
        self.assertEqual(failed["code"], 2)
        trace = failed["modules"][-1]["failure"]
        for name in reversed(names[1:]):
            self.assertEqual(trace["module"], name)
            trace = trace["cause"]
        self.assertEqual(trace, failed["first"])
        self.assertEqual(trace["module"], "Board")

    def test_ordered_exports_at_capacity(self):
        # Eight distinct subjects give the same displayed bit. Move one
        # import to the wrong branch without changing its result.
        def source(name, provider):
            lines = [f"module {name};", "import affine;", "contract alarm = unique bits 1 at 5;"]
            for i in range(8):
                lines.extend([f"branch b{i} id {i} inputs 1 {{", "  equation 1 = 1;",
                              "  project 1 xor 0;", "  observe 1 xor 0;", "}"])
            for i in range(8):
                rhs = f"borrow(Source, p{i}, b{i})" if provider else f"infer(b{i})"
                lines.extend([f"claim p{i} using {rhs};", f"bridge a{i} using observe(p{i});"])
            args = ", ".join(f"a{i}" for i in range(8))
            lines.extend([f"compose result using agree({args});", "conclude result;"])
            return "\n".join(lines) + "\n"

        goal = Goal(dict(format="entalith.observation/1", epoch=5, answer="1", branches=[
            dict(id=i, inputs=1, equations=["1"], rhs="1", project=["1"], offset="0",
                 observe=["1"], bias="0") for i in range(8)]))
        root = replace(self.selected.roots[0], goal=goal)
        chosen = replace(self.selected, scope=ReadScope(("Source", "Alarm")), roots=(root,))
        a, b = source("Source", False), source("Alarm", True)
        exports = [[f"p{i}" for i in reversed(range(8))], []]
        base = self.graph(chosen, [a, b], exports)
        wrong = self.graph(chosen, [a, b.replace("p3, b3", "p4, b3")], exports)
        (good, work), (bad, _) = run(self.ws, [base, wrong])
        self.assertTrue(good["approved"])
        self.assertEqual(len(good["modules"][1]["edges"]), 8)
        self.assertEqual(work["kernel"]["references"], 17)
        self.assertEqual(bad["code"], 1)
        self.assertIn("branch 4, requested 3", bad["reason"])
        self.assertEqual(bad["first"]["premise"], "Source.p4")
        (cold, _), (refusal, _) = run(self.ws, [base, wrong], share=False)
        self.assertEqual(canonical(good), canonical(cold))
        self.assertEqual(canonical(bad), canonical(refusal))

    def test_two_providers_one_contract(self):
        # Two encodings carry opposite flags. Both publish a proof named
        # reading. Enumerate the inputs independently of proof construction.
        providers = [("East", 2, 1), ("West", 3, 0)]

        def branch(label, index, width, parity, views):
            row = "1" * width
            return [f"branch {label} id {index} inputs {width} {{", f"  equation {row} = {parity};",
                    f"  project {row} xor 0;", f"  project {row} xor 1;", *views, "}"]

        bodies, branches, feasible = [], [], set()
        for i, (name, width, parity) in enumerate(providers):
            row = "1" * width
            for word in range(1 << width):
                bit = word.bit_count() % 2
                if bit == parity:
                    feasible.add((bit, 1 - bit))
            branches.append(dict(id=i, inputs=width, equations=[row], rhs=str(parity),
                                 project=[row, row], offset="01"))
            lines = [f"module {name};", "import affine;",
                     f"contract pair = unique bits {parity}{1-parity} at 5;"]
            lines += branch("path", i, width, parity, ["  observe 10 xor 0;", "  observe 01 xor 0;"])
            lines += ["claim reading using infer(path);", "bridge display using observe(reading);",
                      "compose result using agree(display);", "conclude result;"]
            bodies.append("\n".join(lines))
        self.assertEqual(feasible, {(1, 0), (0, 1)})

        def candidate(mask, bias, answer):
            choices = [dict(b, observe=[mask], bias=str(bias)) for b in branches]
            goal = Goal(dict(format="entalith.observation/1", epoch=5, answer=str(answer), branches=choices))
            root = replace(self.selected.roots[0], goal=goal)
            chosen = replace(self.selected, scope=ReadScope(("East", "West", "Alarm")), roots=(root,))
            lines = ["module Alarm;", "import affine;", f"contract alarm = unique bits {answer} at 5;"]
            for i, (_, width, parity) in enumerate(providers):
                lines += branch(f"b{i}", i, width, parity, [f"  observe {mask} xor {bias};"])
            for i, (name, _, _) in enumerate(providers):
                lines.extend([f"claim r{i} using borrow({name}, reading, b{i});",
                              f"bridge a{i} using observe(r{i});"])
            lines += ["compose result using agree(a0, a1);", "conclude result;"]
            return self.graph(chosen, bodies + ["\n".join(lines)], [["reading"], ["reading"], []])

        fixed = candidate("11", 0, 1)
        (base, _), = run(self.ws, [fixed])
        data = packet.pack(fixed.selected, fixed.project, base)
        accepted = refused = 0
        for mask in ("00", "01", "10", "11"):
            cases = [candidate(mask, bias, answer) for bias in range(2) for answer in range(2)]
            values = {a * int(mask[0]) ^ b * int(mask[1]) for a, b in feasible}
            hinted = run(self.ws, [replace(c, previous=data) for c in cases])
            fresh = run(self.ws, cases, share=False)
            for k, ((report, work), (clean, _)) in enumerate(zip(hinted, fresh, strict=True)):
                self.assertEqual(canonical(report), canonical(clean))
                self.assertEqual(work["recipes"], ["East.reading", "West.reading"])
                bias, answer = divmod(k, 2)
                if values == {answer ^ bias}:
                    self.assertTrue(report["approved"])
                    accepted += 1
                else:
                    self.assertEqual(report["code"], 1)
                    self.assertEqual(report["first"]["module"], "Alarm")
                    refused += 1
        self.assertEqual((accepted, refused), (4, 12))

    def test_ill_shaped_recipes(self):
        for bad in [dict(input=True), dict(input=-1), dict(input=2**32), dict(mix=[1, False]),
                    dict(mix=[0]*17), dict(subject={}), dict(driver="bad")]:
            previous = copy.deepcopy(self.report)
            previous["modules"][0]["recipes"][0]["recipe"].update(bad)
            with self.assertRaisesRegex(ValueError, "projection recipe"):
                packet.suggestions(previous, self.project, self.scope)
        for duplicate in ("modules", "recipes"):
            previous = copy.deepcopy(self.report)
            items = previous["modules"] if duplicate == "modules" else previous["modules"][0]["recipes"]
            items.append(items[0])
            with self.assertRaises(ValueError):
                packet.suggestions(previous, self.project, self.scope)

    def test_noncanonical_and_false_proposals(self):
        requests = []
        for bad in [dict(input=1), dict(input=0), dict(input=18), dict(value=0),
                    dict(mix=[3, 1]), dict(mix=[3]), dict(mix=[3, 6])]:
            # Input 1 is another valid witness for the same statement.
            p = packet.envelope(self.data)
            p["report"]["modules"][0]["recipes"][0]["recipe"].update(bad)
            requests.append(replace(self.item, previous=canonical(p)))
        for report, work in run(self.ws, requests):
            self.assertEqual(work["recipes"], ["Pulse.tick"])
            self.assertEqual(packet.pack(self.selected, self.project, report), self.data)

    def test_verdict_never_imported(self):
        p = packet.envelope(self.data)
        p["report"].update(code=1, approved=False, status="REJECTED")
        p["selection"] = p["project"] = None
        p["report"]["modules"][0]["report"]["dependencies"] = []
        (report, work), = run(self.ws, [replace(self.item, previous=canonical(p))])
        self.assertEqual(work["recipes"], ["Board.reading", "Pulse.tick"])
        self.assertEqual(packet.pack(self.selected, self.project, report), self.data)
        p["report"]["environment"]["files"].pop("audit/Kernel.lean")
        (report, work), = run(self.ws, [replace(self.item, previous=canonical(p))])
        self.assertEqual(work["recipes"], [])
        self.assertEqual(packet.pack(self.selected, self.project, report), self.data)


if __name__ == "__main__":
    unittest.main()
