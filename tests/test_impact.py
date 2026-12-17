"""Saved project forecasts are scoped observations, never proof inputs."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import replace
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from frontend import Analyzer, Prepared
from goals import canonical
from project_files import Project, Selection
import project_packet as packet
from projects import Submission, run
from repair.project import Inputs, compare, forecast
from replay import Review, Workspace, installation
from server.documents import Document
from server.impact import Impact as Snapshot, Request
from server.scheduler import AnalysisQueue
from server.submission import Runner

PREPARED = Q = None


def change(item, label, old, new):
    project = item.project
    before = list(project.sources)
    index = project.order.index(label)
    if old not in before[index]:
        raise AssertionError(label)
    before[index] = before[index].replace(old, new, 1)
    return replace(item, project=replace(project, sources=tuple(before)))


class Impact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = Review.load()
        cls.prefix = installation(None, cls.review)
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.home = Path(tmp.name)
        imports = None
        if Q:
            imports = cls.home / "imports"
            imports.mkdir()
            (imports / "GraphFace.lean").write_bytes(cls.review.upstream(Q, "GraphFace"))
        root = cls.home / "check"
        root.mkdir()
        cls.ws = Workspace(cls.review, root, installed=cls.prefix, approved_imports=imports)
        cls.prepared = Prepared.load(cls.review, PREPARED, cls.prefix)

    def starting(self, name):
        selection = Selection.read(ROOT / f"goals/{name}/roots.json", self.review)
        source = Project.read(ROOT / f"contracts/{name}/project.json", selection)
        (result, _), = run(self.ws, [Submission(selection, source)])
        return Inputs(self.review, selection, source, packet.pack(selection, source, result))

    def check(self, item, expected):
        async def before():
            analyzer = Analyzer(self.prepared)
            try:
                return await forecast(item, analyzer, upstream=self.ws.reader())
            finally:
                await analyzer.close()

        prediction = asyncio.run(before())
        self.assertEqual(prediction["predicted"], expected, prediction)
        self.assertIs(prediction["approved"], False)
        (actual, _), = run(self.ws, [Submission(item.selected, item.project)], share=False, intern=False)
        summary = compare(item, prediction, actual)
        self.assertFalse(summary["missed"])
        self.assertFalse(summary["approved"])
        print(item.selected.profile, summary, flush=True)
        return prediction, actual, summary

    def test_binding(self):
        base = self.starting("board")
        candidate = change(base, "Board", "at 42", "at 43")
        plan, post, score = self.check(candidate, ["Board", "Alarm", "Service"])
        self.assertEqual(score["failed_roots"], ["Alarm", "Service"])
        self.assertEqual(score["first"]["premise"], "Board.reading")
        diff = plan["modules"]["Board"]["first"]
        self.assertEqual((diff["was"], diff["now"], diff["current"]["line"]), ("42", "43", 3))
        self.assertEqual(plan["candidates"], ["Pulse"])
        for key in candidate.binding():
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "stale"):
                compare(candidate, plan | {key: "0"*64}, post)
        for update in [dict(predicted=[]), dict(unknown=["Pulse"]), dict(candidates=[]),
                       dict(modules=None), dict(approved=True)]:
            with self.subTest(update=update), self.assertRaises(ValueError):
                compare(candidate, plan | update, post)
        for update in [dict(approved=True), dict(mode="audit-project"), dict(code=False),
                       dict(roots=[]), dict(lean="other"), dict(policy="advisory"),
                       dict(reason="different failure"), dict(first=None),
                       dict(first=dict(post["first"], module="Pulse")),
                       dict(first=dict(post["first"], line=True)),
                       dict(modules=list(reversed(post["modules"]))),
                       dict(modules=[dict(m, report=None) for m in post["modules"]])]:
            with self.subTest(field=list(update)), self.assertRaises(ValueError):
                compare(candidate, plan, post | update)
        self.assertEqual(asyncio.run(forecast(candidate, None))["unknown"], list(base.project.order))
        prior = packet.envelope(base.previous)
        earlier = prior["report"]
        rows = earlier["modules"]
        for update in [dict(approved=False), dict(policy="other"), dict(selection_sha256="0"*64),
                       dict(modules=rows[:-1]), dict(modules=rows + rows[:1]),
                       dict(modules=[dict(rows[0], source_sha256="f"*64), *rows[1:]])]:
            wrong = replace(candidate, previous=canonical(dict(prior, report=earlier | update)))
            with self.subTest(key=list(update)), self.assertRaises(ValueError):
                asyncio.run(forecast(wrong, None))
            with self.subTest(key=list(update)), self.assertRaises(ValueError):
                compare(wrong, plan | wrong.binding(), post)
        prior["report"]["environment"] = {}
        lost = replace(base, previous=canonical(prior))
        self.assertEqual(asyncio.run(forecast(lost, None))["unknown"], list(base.project.order))
        previous = self.home / "previous"
        previous.write_bytes(base.previous)
        cli = [ROOT / "bin/entalith-repair", "--project", ROOT / "contracts/board/project.json",
               "--expect", ROOT / "goals/board/roots.json", "--previous", previous, "--json"]
        path, record = self.home / "plan", self.home / "result"
        path.write_bytes(subprocess.check_output([*cli, "--prepared", PREPARED]))
        self.assertEqual(json.loads(path.read_bytes())["candidates"], list(base.project.order))
        record.write_bytes(canonical(packet.envelope(base.previous)["report"]))
        self.assertEqual(json.loads(subprocess.check_output([*cli, "--compare", path, record]))["affected"], [])
        record.write_bytes(canonical(post))
        result = subprocess.run([*cli, "--compare", path, record], capture_output=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn("stale", json.loads(result.stdout)["notes"][0])

    def test_export_preview(self):
        base = self.starting("board")
        changed = change(change(base, "Board", "bits 11", "bits 01"),
                         "Board", "observe 10 xor 0", "observe 10 xor 1")

        class Counted(Analyzer):
            async def query(worker, text, selected=None, *, compact=False):
                seen.append((text, compact))
                return await super().query(text, selected, compact=compact)

        async def estimate(queued):
            worker = Counted(self.prepared)
            service = AnalysisQueue(worker) if queued else worker
            try:
                return await forecast(changed, service)
            finally:
                await service.close()

        results = []
        for queued in (False, True):
            seen = []
            results.append(asyncio.run(estimate(queued)))
            self.assertEqual(len(seen), 5)
            self.assertEqual(sum(not compact for _, compact in seen), 2)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0]["predicted"], ["Board"])
        self.assertEqual(list(results[0]["modules"]["Board"]["stable_exports"]), ["reading"])

    def test_editor_snapshot(self):
        runner = Runner(self.review, self.prefix, self.home)
        for project, question in (("board", "board/roots"), ("group", "board/scoped"),
                                  ("literals", "literals/roots"), ("address", "address/roots")):
            with self.subTest(project=project), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                src = shutil.copytree(ROOT / "contracts" / project, folder / "sources")
                previous = folder / "prior.vproof"
                previous.write_bytes(b"captured only")
                path = next(src.glob("*.ent"))
                doc = Document(path.as_uri(), 1, 1, path.read_text())
                opened = {doc.uri: doc}
                request = Request(path, src / "project.json", ROOT / f"goals/{question}.json", previous, True)
                snapshot = Snapshot.capture(runner, request, opened)
                self.assertTrue(snapshot.matches(runner, opened))
                self.assertEqual(snapshot.needs_imports, project == "address")
                manifest, expect = snapshot.write(folder)
                self.assertEqual(Inputs.read(self.review, manifest, expect, previous), snapshot.item)
                doc.version += 1
                self.assertFalse(snapshot.matches(runner, opened))
                doc.version -= 1
                other = next(p for p in src.glob("*.ent") if p != path)
                content = other.read_bytes()
                other.write_bytes(content + b" ")
                other.write_bytes(content)
                self.assertFalse(snapshot.matches(runner, opened))
                with self.assertRaisesRegex(ValueError, "belong"):
                    Snapshot.capture(runner, replace(request, source=src / "Extra.ent"), opened)

    def test_codebook(self):
        item = change(self.starting("literals"), "Original", "00010203", "01010203")
        _, post, score = self.check(item, ["Original", "Bank", "Exact"])
        self.assertFalse(post["approved"])
        self.assertEqual(score["failed_roots"], ["Bank", "Exact"])

    def test_address(self):
        if not Q:
            self.skipTest("supply --qristal to replay the third profile")
        item = change(self.starting("address"), "Seam", "arc 3 9 2 1 5", "arc 3 9 2 1 6")
        self.assertEqual(asyncio.run(forecast(item, None))["unknown"], ["Seam", "Corner"])
        _, post, score = self.check(item, ["Seam", "Corner"])
        self.assertFalse(post["approved"])
        self.assertEqual(score["failed_roots"], ["Corner"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--qristal", type=Path)
    args, rest = parser.parse_known_args()
    PREPARED, Q = args.prepared, args.qristal
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
