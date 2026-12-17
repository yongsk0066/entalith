"""Use real, framed stdio and fresh installed sources. No editor dependencies."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import fields, replace
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT), str(ROOT / "experiments/wasm"),
                str(ROOT / "tests")]
from contract_cases import cases, image_bytes
from frontend import Analyzer, Prepared, prepare
from goals import canonical
from images import neighbor
from lsp_client import Wire, launcher
from sampling_cases import suite as sampling_cases
from replay import Review, ReviewError, digest, installation
from server.lifetime import Context, Ledger, agrees
from server.navigation import View, progress
from server.submission import Runner, Selection

PREPARED = IMPORTS = None


def analysis_inputs(review):
    for row in cases(review, IMPORTS is not None, image_bytes(review), neighbor()):
        yield row.name, row.submission
    for row in sampling_cases():
        yield "sampling/" + row.name, row.item


def contract(name):
    return (ROOT / f"contracts/{name}.ent").read_text()


def preview_inputs():
    # A plan or one module of a project is opened without an independent
    # target. Keep names distinct for files shared by several projects.
    for path in sorted((ROOT / "examples").glob("*.ent")):
        yield path.name, path.read_text()
    for project in sorted((ROOT / "contracts").glob("*/project.json")):
        for path in sorted(project.parent.glob("*.ent")):
            yield str(path.relative_to(ROOT)), path.read_text()


def server_args():
    return ["--prepared", PREPARED, *(["--imports", IMPORTS] if IMPORTS else [])]


class Protocol(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="editor directory ")
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.path = self.cwd / "reader file.ent"
        self.doc = {"uri": self.path.as_uri(), "version": 1}
        self.s = Wire(self.cwd, *server_args())
        self.addCleanup(self.s.stop)
        self.s.write(b"{")
        self.assertEqual(self.s.receive(None)["error"]["code"], -32700)
        early = self.s.send("textDocument/hover")
        self.assertEqual(self.s.receive(early)["error"]["code"], -32002)
        caps = self.s.call("initialize", {"capabilities": {}, "rootUri": self.cwd.as_uri()})
        self.assertEqual(caps["serverInfo"]["version"],
                         tomllib.loads((ROOT / "lakefile.toml").read_text())["version"])
        self.assertEqual(caps["capabilities"]["positionEncoding"], "utf-16")
        self.assertEqual(caps["capabilities"]["textDocumentSync"]["change"], 1)
        interface = json.loads((ROOT / "experiments/handoff/interfaces.json").read_bytes())
        self.assertEqual(caps["capabilities"]["experimental"]["entalith"], interface["capabilities"])
        self.s.notify("initialized", {})

    def open(self, text):
        self.s.notify("textDocument/didOpen",
                      {"textDocument": dict(self.doc, languageId="entalith", text=text)})

    def change(self, text):
        self.doc["version"] += 1
        self.s.notify("textDocument/didChange",
                      {"textDocument": self.doc, "contentChanges": [{"text": text}]})

    def query(self, name="documentSymbol", line=0, col=0):
        return self.s.call("textDocument/" + name, {"textDocument": self.doc,
                           "position": {"line": line, "character": col}})

    def command(self, mode, **selection):
        return self.s.send("workspace/executeCommand", {"command": "entalith." + mode,
                           "arguments": [{**self.doc, **selection}]})

    def errors(self):
        self.query()
        msg = next(x["params"] for x in reversed(self.s.log)
                   if x["method"] == "textDocument/publishDiagnostics")
        self.assertEqual(msg["version"], self.doc["version"])
        return msg["diagnostics"]

    def offer(self, expect="reader17", **options):
        response = self.s.receive(self.command("repair", expect=expect, **options))
        self.assertIn("result", response)
        result = response["result"]
        report = result["report"]
        self.assertIs(report["approved"], False)
        self.assertEqual(report["source_sha256"], digest(self.path.read_bytes()))
        self.assertEqual(report["inputs"], result["inputs"])
        return result

    def choose(self, result, index=0, **extra):
        key = result["report"]["proposals"][index]["id"]
        return self.s.receive(self.command("resolveRepair", offer=result["offer"], proposal=key, **extra))

    def test_review_preview(self):
        text = contract("paused").replace("\n", "\r\n").rstrip()
        self.path.write_bytes(text.encode())
        self.open(text)
        hover = self.query("hover", 10, 51)["contents"]["value"]
        for part in ("Source goal · Reader.GlobalBytes", "Earlier evidence · none",
                     "Matching rules · right", "join.branchB"):
            self.assertIn(part, hover)
        for index, rule in enumerate(("join", "exclude")):
            offer = self.offer()
            report = offer["report"]
            self.assertEqual([p["route"] for p in report["proposals"]], ["join", "exclude"])
            change = report["proposals"][index]
            self.assertIn("using " + rule, change["diff"])
            self.assertIn("claim", change["diff"])
            self.assertNotIn("text", change)
            chosen = self.choose(offer, index)["result"]["report"]
            self.assertIs(chosen["approved"], False)
            self.assertEqual(chosen["goal_sha256"], report["goal_sha256"])
            self.assertEqual(digest(chosen["text"].encode()), change["proposed_sha256"])
            self.assertIn("-- B was suspended", chosen["text"])
            self.assertFalse(chosen["text"].endswith("\n"))
            self.assertNotIn("\n", chosen["text"].replace("\r\n", ""))
            self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        self.assertEqual(self.path.read_bytes(), text.encode())
        self.assertEqual(list(self.cwd.iterdir()), [self.path])
        self.assertIn("Analysis only", self.query("hover", 10, 51)["contents"]["value"])

    def test_recycled_id_does_not_withdraw_an_unrelated_offer(self):
        self.path.write_text(contract("paused"))
        self.open(self.path.read_text())
        offer = self.offer()
        number = self.s.seq
        self.s.write(json.dumps(dict(jsonrpc="2.0", id=number, method="textDocument/documentSymbol",
                                     params=dict(textDocument=self.doc))).encode())
        self.assertIn("result", self.s.receive(number))
        self.s.notify("$/cancelRequest", {"id": number})
        self.assertIn("result", self.choose(offer))
        self.assertEqual(self.s.replies.count(number), 2)

    def test_expired_edits(self):
        text = contract("paused")
        self.path.write_text(text)
        self.open(text)
        offer = self.offer()
        self.change(text + "-- transient\n")
        self.change(text)
        self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        offer = self.offer()
        self.s.notify("textDocument/didClose", {"textDocument": self.doc})
        self.open(text)
        self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        for method in ("workspace/didChangeWatchedFiles", "workspace/didChangeConfiguration"):
            offer = self.offer()
            self.s.notify(method, {})
            self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        offer = self.offer()
        self.s.notify("$/cancelRequest", {"id": self.s.seq})
        self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        old, offer = self.offer(), self.offer()
        self.assertNotEqual(offer["offer"], old["offer"])
        self.assertEqual(self.choose(old)["error"]["code"], -32801)
        self.assertEqual(self.choose(offer, text="fake")["error"]["code"], -32602)
        self.assertEqual(self.choose(offer, expect="reader18")["error"]["code"], -32602)
        self.path.write_text(text + "-- outside\n")
        self.assertEqual(self.choose(offer)["error"]["code"], -32801)
        self.path.write_text(text)
        for args in (dict(generate=1), dict(bundle=str(self.cwd / "unauthorized.vproof")), dict(policy="other")):
            err = self.s.receive(self.command("repair", expect="reader17", **args))
            self.assertEqual(err["error"]["code"], -32602)
        self.assertIn("result", self.choose(self.offer()))
        self.assertEqual(self.path.read_text(), text)
        self.assertFalse(list(self.cwd.glob("*.vproof")))

    def test_goal_edit_and_restore(self):
        text = contract("recovery").replace("witness 100;", "witness 000;")
        goal = self.cwd / "independent.json"
        raw = (ROOT / "goals/recovery.json").read_bytes()
        self.path.write_text(text)
        self.open(text)
        goal.write_bytes(raw)
        manual = self.offer(str(goal))["report"]
        self.assertFalse(manual["proposals"])
        self.assertIn("valid witness", " ".join(manual["notes"]))
        for restore in (False, True):
            offer = self.offer(str(goal), generate=True)
            replacement = self.cwd / "changed"
            replacement.write_bytes(raw + b" ")
            replacement.replace(goal)
            if restore:
                goal.write_bytes(raw)
            self.assertEqual(self.choose(offer)["error"]["code"], -32801)
            goal.write_bytes(raw)
        offer = self.offer(str(goal), generate=True)
        fixed = self.choose(offer)["result"]["report"]
        self.assertEqual(fixed["text"], contract("recovery"))
        self.assertEqual(self.path.read_text(), text)
        self.assertEqual(goal.read_bytes(), raw)

    def test_change_capture(self):
        text = contract("recovery")
        damaged = text.replace("witness 100;", "witness 000;")
        self.path.write_text(damaged)
        self.open(damaged)
        previous = self.cwd / "base.ent"
        previous.write_text(text)
        question = self.cwd / "base.json"
        goal = ROOT / "goals/recovery.json"
        question.write_bytes(goal.read_bytes())
        args = dict(expect=str(goal), previous=str(previous), previousExpect=str(question), generate=True)
        for path in (previous, question):
            reply = self.offer(**args)
            self.assertIn(str(path), reply["watched"])
            self.assertFalse(reply["report"]["impact"]["question_changed"])
            old = path.read_bytes()
            path.write_bytes(old + b" ")
            path.write_bytes(old)
            self.assertEqual(self.choose(reply)["error"]["code"], -32801)
        resolved = self.choose(self.offer(**args))["result"]["report"]
        self.assertEqual(resolved["text"], text)
        for mode in ("check", "verify", "audit"):
            error = self.s.receive(self.command(mode, **args))["error"]
            self.assertEqual(error["code"], -32602)
        partial = dict(args)
        del partial["previous"]
        self.assertEqual(self.s.receive(self.command("repair", **partial))["error"]["code"], -32602)

    def test_refresh_contract(self):
        app = ROOT / "experiments/application"
        old = (app / "submissions/join-ent-base/proof.ent").read_bytes()
        self.path.write_bytes(old)
        self.open(old.decode("ascii"))
        question = self.cwd / "earlier.json"
        question.write_bytes((app / "join/base/goal.json").read_bytes())
        args = dict(refresh=True, previousExpect=str(question), generate=True)
        now = str(app / "join/one/goal.json")
        for extra in (dict(refresh=1), dict(previous=str(self.path)), dict(artifact=str(self.path))):
            msg = self.s.receive(self.command("repair", expect=now, **{**args, **extra}))
            self.assertEqual(msg["error"]["code"], -32602)
        offer = self.offer(now, **args)
        self.assertEqual(offer["watched"].count(str(self.path)), 1)
        repaired = self.choose(offer)["result"]["report"]
        self.assertFalse(repaired["approved"])
        self.assertFalse(repaired["attachment"])
        self.assertIn("at 802", repaired["text"])
        self.assertEqual(self.path.read_bytes(), old)
        for change in (True, False):
            offer = self.offer(str(app / "join/two/goal.json"), **args)
            info = offer["report"]
            self.assertFalse(info["proposals"])
            attachment, = info["attachments"]
            if change:
                data = question.read_bytes()
                question.write_bytes(data + b" ")
                question.write_bytes(data)
            msg = self.s.receive(self.command("resolveRepair", offer=offer["offer"], attachment=attachment["id"]))
            if change:
                self.assertEqual(msg["error"]["code"], -32801)
                continue
            result = msg["result"]["report"]
            self.assertTrue(result["attachment"])
            self.assertFalse(result["approved"])
            self.assertEqual(json.loads(result["text"]), info["obstruction"])
            self.assertEqual(digest(result["text"].encode()), attachment["proposed_sha256"])
            self.assertEqual(self.path.read_bytes(), old)
            msg = self.s.receive(self.command("resolveRepair", offer=offer["offer"], attachment=attachment["id"]))
            self.assertEqual(msg["error"]["code"], -32801)

    def test_saved_project_impact(self):
        project = self.cwd / "input"
        shutil.copytree(ROOT / "contracts/board", project)
        self.path = project / "Alarm.ent"
        self.doc["uri"] = self.path.as_uri()
        self.open(self.path.read_text())
        old = self.cwd / "base.vproof"
        manifest = project / "project.json"
        roots = ROOT / "goals/board/roots.json"
        subprocess.check_output([ROOT / "bin/entalith", "project", manifest,
                                 "--expect", roots, "--bundle", old])
        inputs = dict(expect=str(roots), previous=str(old), project=str(manifest), replay=False)
        for bad in (dict(replay=1), dict(previous=str(manifest)), dict(project=str(roots)),
                    dict(generate=True), dict(bundle=str(self.cwd / "unexpected.vproof"))):
            reply = self.s.receive(self.command("impact", **(inputs | bad)))
            self.assertEqual(reply["error"]["code"], -32602)
        other = project / "Board.ent"
        other.write_text(other.read_text().replace("at 42", "at 43"))
        dirty = dict(uri=other.as_uri(), version=1)
        self.s.notify("textDocument/didOpen", {"textDocument": dict(
            dirty, languageId="entalith", text=other.read_text() + "\n")})
        refusal = self.s.receive(self.command("impact", **inputs))
        self.assertIn("save all", refusal["error"]["message"])
        self.s.notify("textDocument/didClose", {"textDocument": dirty})
        reply = self.s.receive(self.command("impact", **inputs))["result"]
        self.assertNotIn("offer", reply)
        saved = reply["report"]
        self.assertIs(saved["approved"], False)
        self.assertIsNone(saved["comparison"])
        self.assertEqual(saved["forecast"]["predicted"], ["Board", "Alarm", "Service"])
        self.assertEqual(saved["forecast"]["candidates"], ["Pulse"])
        replay = dict(inputs, replay=True)
        cancelled = self.command("impact", **replay)
        self.s.notify("$/cancelRequest", {"id": cancelled})
        self.assertEqual(self.s.receive(cancelled)["error"]["code"], -32800)
        checked = self.s.receive(self.command("impact", **replay))["result"]["report"]
        self.assertEqual(checked["forecast"], saved["forecast"])
        self.assertIs(checked["approved"], False)
        self.assertEqual(checked["comparison"]["first"]["premise"], "Board.reading")
        self.assertEqual(checked["comparison"]["failed_roots"], ["Alarm", "Service"])
        self.assertEqual(checked["comparison"]["missed"], [])
        self.assertIn("borrow needs the project context", self.errors()[0]["message"])
        self.assertEqual(list(self.cwd.rglob("*.vproof")), [old])

    def test_project_roles(self):
        self.open(contract("board/Alarm"))
        problem, = self.errors()
        self.assertIn("borrow needs the project context", problem["message"])
        for col in (27, 35):
            self.assertIsNone(self.query("definition", 12, col))
        self.assertEqual(self.query("definition", 12, 43)["range"]["start"],
                         {"line": 4, "character": 7})
        self.assertEqual([x["label"] for x in self.query("completion", 12, 43)], ["pair"])
        board = contract("board/Board")
        self.change(board)
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.query("definition", 13, 28)["range"]["start"]["line"], 4)
        hover = self.query("hover", 13, 8)["contents"]["value"]
        self.assertIn("Raw pair = 11 at 42", hover)
        self.assertIn("Analysis only", hover)
        self.change(board.replace("project 1111", "project 1110"))
        problem, = self.errors()
        self.assertIn("projection row 0 is not determined", problem["message"])
        self.assertEqual(problem["range"]["start"], {"line": 13, "character": 26})

        self.change(contract("literals/Original"))
        problem, = self.errors()
        self.assertIn("import codebook requires a project and an independent root", problem["message"])
        self.assertIn("codebook", [item["label"] for item in self.query("completion", 1, 8)])
        self.assertEqual(self.query("definition", 55, 28)["range"]["start"],
                         {"line": 4, "character": 6})
        self.assertEqual([x["label"] for x in self.query("completion", 55, 28)], ["samples"])
        self.change("module Sample;\nimport codebook;\ncontract generator = encoding 7 at 811;\ntable data {\n  ")
        self.assertEqual([x["label"] for x in self.query("completion", 4, 2)], ["map", "code", "read"])
        bank = contract("literals/Bank")
        for text in (bank, bank.replace("Original, correct", "archive, archive")):
            self.change(text)
            for col in (28, 38):
                self.assertIsNone(self.query("definition", 8, col))
                self.assertEqual(self.query("completion", 8, col), [])
            self.assertEqual(self.query("definition", 8, 47)["range"]["start"],
                             {"line": 4, "character": 7})
            self.assertEqual([x["label"] for x in self.query("completion", 8, 47)], ["archive"])

    def test_relative_address_roles(self):
        text = contract("address/Seam")
        self.open(text)
        problem, = self.errors()
        self.assertIn("import address requires a project and an independent root", problem["message"])
        self.assertIn("address", [i["label"] for i in self.query("completion", 1, 8)])
        line = next(i for i, row in enumerate(text.splitlines()) if "using certify" in row)
        self.assertEqual(self.query("definition", line, 28)["range"]["start"], {"line": 4, "character": 6})
        self.assertEqual([i["label"] for i in self.query("completion", line, 28)], ["trace"])
        self.change(text.replace("point 0 0 0;", "point 0 n0 0;"))
        error, = self.errors()
        self.assertIn("use 0 for zero", error["message"])
        self.assertEqual(error["range"]["start"], {"line": 5, "character": 10})

        self.change(contract("address/Corner"))
        self.assertEqual(self.query("definition", 8, 39)["range"]["start"], {"line": 4, "character": 6})
        self.assertEqual([i["label"] for i in self.query("completion", 8, 39)], ["corner"])
        # A provider and its export can never resolve to a coincident local symbol.
        for col in (26, 32):
            self.assertIsNone(self.query("definition", 8, col))
        self.assertEqual(self.query("definition", 9, 31)["range"]["start"], {"line": 8, "character": 6})
        self.change(contract("address/Corner").replace("vertex 3;", "vertex 25;"))
        error, = self.errors()
        self.assertIn("0..24", error["message"])

    def test_recovery_and_roles(self):
        self.open(contract("repeat"))
        for col, slot in ((27, 0), (41, 2)):
            definition = self.query("definition", 13, col)
            self.assertEqual(definition["range"]["start"], {"line": 11, "character": 8})
            self.assertIn(f"Slot {slot}", self.query("hover", 13, col)["contents"]["value"])
            self.assertEqual([i["label"] for i in self.query("completion", 13, col)], ["call"])
        self.change(contract("recovery"))
        east = self.query("hover", 36, 14)["contents"]["value"]
        self.assertIn("factor(r) → Raw east = 11 at 17", east)
        self.assertNotIn("west", east)
        offer = next(o for o in self.query("completion", 36, 14) if o["label"] == "factor")
        self.assertEqual(offer["detail"], "factor(r) → Raw east = 11 at 17")
        self.change(contract("neighbor").replace("  call 0 12 returns 42;", "  "))
        self.assertIn("call", [i["label"] for i in self.query("completion", 5, 2)])
        self.assertIsNone(self.query("definition", 10, 2))
        self.change(contract("covered").replace("claim a using left;", "\tclaim a using 😀;")
                    .replace("\n", "\r\n"))
        problem, = self.errors()
        self.assertEqual(problem["range"], {"start": {"line": 8, "character": 15},
                                            "end": {"line": 8, "character": 17}})
        self.assertIn("b", [x["name"] for x in self.query()])
        self.assertEqual(self.query("definition", 10, 53)["range"]["start"]["line"], 9)
        self.change(contract("covered"))
        self.assertEqual(self.errors(), [])
        self.assertIn("Analysis only", self.query("hover", 10, 53)["contents"]["value"])
        self.assertFalse(self.path.exists())
        self.change("x"*16385)
        self.assertIn("16384", self.errors()[0]["message"])
        self.change(contract("family"))
        self.assertEqual(self.errors(), [])
        self.assertIn("boardA.observe", self.query("hover", 18, 13)["contents"]["value"])

    def test_declarations_stop_at_first_proof(self):
        self.open("")
        for name, blocks, steps in (
            ("family", {"branch", "certificate"}, {"claim", "bridge", "compose"}),
            ("neighbor", {"trace"}, {"claim"}),
            ("sampling/early", {"candidates", "schedule"}, {"claim", "compose"}),
            ("literals/Bank", {"table", "filter"}, {"claim", "compose"}),
        ):
            with self.subTest(name=name):
                lines = contract(name).splitlines()
                i = next(i for i, line in enumerate(lines) if line.startswith(("claim ", "compose ")))
                lines[i:i+1] = ["", lines[i], ""]
                self.change("\n".join(lines) + "\n")
                if name == "literals/Bank":
                    problem, = self.errors()
                    self.assertIn("requires a project", problem["message"])
                else:
                    self.assertEqual(self.errors(), [])
                for line, expected in ((i, blocks | steps | {"conclude"}),
                                       (i+2, steps | {"conclude"}), (len(lines), set())):
                    self.assertEqual({x["label"] for x in self.query("completion", line, 0)}, expected)

    def test_unfinished_block(self):
        self.open(contract("neighbor").replace("trace edge {", "trace {")
                  .replace("  byte 0 equals 12;", "  "))
        self.assertTrue(self.errors())
        self.assertEqual([i["label"] for i in self.query("completion", 6, 2)],
                         ["call", "trap", "byte", "write", "grow", "pages"])
        self.assertNotIn("edge", [item["name"] for item in self.query()])

    def test_save_disagreement_requires_new_sync(self):
        self.path.write_text(contract("covered"))
        self.open(self.path.read_text())
        self.assertEqual(self.errors(), [])
        self.s.notify("textDocument/didSave", {"textDocument": self.doc, "text": "other"})
        for mode in ("check", "verify", "repair"):
            failed = self.s.receive(self.command(mode, expect="reader17"))
            self.assertEqual(failed["error"]["code"], -32801)
        self.change(self.path.read_text())
        self.assertEqual(self.errors(), [])
        self.assertFalse(self.offer()["report"]["approved"])

    def test_selected_catalogue(self):
        text = contract("upstream")
        self.open(text)
        if IMPORTS is None:
            self.assertIn("qristal17 unavailable", self.errors()[0]["message"])
            return
        self.assertEqual(self.errors(), [])
        self.path.write_text(text)
        reply = self.s.receive(self.command("verify", expect="qristal17"), 420)
        self.assertEqual(reply["result"]["report"]["status"], "ACCEPTED")

    def test_no_workspace_build_or_implicit_selection(self):
        payload = 'import Lake\n#eval IO.FS.writeFile "ran" "bad"\n'
        (self.cwd / "lakefile.lean").write_text(payload)
        (self.cwd / "lean-toolchain").write_text("missing")
        (self.cwd / "json.py").write_text("raise RuntimeError('unexpected import')\n")
        self.open(payload)
        self.assertTrue(self.errors())
        self.change(contract("covered"))
        self.assertEqual(self.errors(), [])
        self.assertFalse((self.cwd / ".lake").exists())
        self.assertFalse((self.cwd / "ran").exists())
        self.assertIn("save", self.s.receive(self.command("verify", expect="reader17"))["error"]["message"])
        self.path.write_text(contract("stale"))
        self.s.notify("textDocument/didSave", {"textDocument": self.doc})
        for options in ({}, {"expect": "reader17", "policy": "other"},
                        {"expect": "relative.json"}, {"expect": "reader17"}):
            self.assertEqual(self.s.receive(self.command("verify", **options))["error"]["code"], -32602)
        self.assertEqual(self.s.receive(self.command("check", version=1))["error"]["code"], -32801)

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed for the standalone program fixture")
    def test_status_flag_on_an_unregistered_program(self):
        work = self.cwd / "flag"
        subprocess.run(["node", ROOT / "experiments/editor/flag/prepare.mjs", work],
                       cwd=self.cwd, check=True, timeout=30)
        self.path.write_bytes((work / "clear.ent").read_bytes())
        self.open(self.path.read_text())
        self.assertEqual(self.errors(), [])
        program = work / "program.wasm"
        expected = work / "expected.json"
        packet = work / "flag.vproof"
        args = {"artifact": str(program), "expect": str(expected), "bundle": str(packet)}

        def verify(name):
            for path, suffix in ((program, ".wasm"), (expected, ".json")):
                path.write_bytes((work / (name + suffix)).read_bytes())
            req = self.command("verify", **args)
            return self.s.receive(req, 420)["result"]["report"]

        failed = verify("marker")
        self.assertEqual(failed["status"], "REJECTED")
        self.assertFalse(packet.exists())
        self.assertEqual(failed["checked"], [])
        error, = self.errors()
        self.assertEqual(error["range"]["start"], {"line": 8, "character": 2})
        self.assertIn("expected 0, observed 1", error["message"])
        approved = verify("payload")
        self.assertEqual(approved["status"], "ACCEPTED")
        self.assertEqual(failed["source_sha256"], approved["source_sha256"])
        self.assertNotEqual(failed["goal_sha256"], approved["goal_sha256"])
        self.assertEqual(self.errors(), [])
        self.assertEqual(digest(packet.read_bytes()), approved["bundle_sha256"])
        program.write_bytes((work / "marker.wasm").read_bytes())
        self.assertIn("Analysis only", self.query("hover", 8, 3)["contents"]["value"])
        refusal = self.s.receive(self.command("audit", **args), 420)["result"]["report"]
        self.assertEqual(refusal["status"], "REJECTED")
        self.assertIn("supplied artifact", refusal["reason"])

    def test_fresh_verification_and_cancellation(self):
        self.path.write_text(contract("paused"))
        self.open(self.path.read_text())
        self.assertIn("Reader.Right", self.errors()[0]["message"])
        request = self.command("verify", expect="reader17")
        self.assertIn("answer", [d["name"] for d in self.query()])
        self.s.notify("$/cancelRequest", {"id": request})
        self.assertEqual(self.s.receive(request)["error"]["code"], -32800)
        request = self.command("verify", expect="reader17")
        self.change(contract("covered"))
        self.assertEqual(self.s.receive(request)["error"]["code"], -32801)
        self.assertEqual(self.errors(), [])
        self.path.write_text(contract("covered"))
        self.s.notify("textDocument/didSave", {"textDocument": self.doc, "text": self.path.read_text()})
        self.change(contract("stale"))
        mismatch = self.s.receive(self.command("verify", expect="reader17"))
        self.assertIn("save", mismatch["error"]["message"])
        # A clean undo is a new request on byte-identical saved content.
        self.change(contract("covered"))
        bundle = self.cwd / "proof.vproof"
        req = self.command("verify", expect="reader17", bundle=str(bundle))
        answer = self.s.receive(req, 420)["result"]
        self.assertEqual(answer["report"]["status"], "ACCEPTED")
        self.assertEqual(answer["report"]["bundle_sha256"], digest(bundle.read_bytes()))
        self.assertNotIn("opened", json.loads(bundle.read_bytes())["report"])
        self.s.notify("$/cancelRequest", {"id": req})
        self.assertIn("ACCEPTED", self.query("hover", 10, 53)["contents"]["value"])
        self.assertNotIn(req, self.s.responses)
        self.s.notify("workspace/didChangeConfiguration", {"settings": {}})
        self.assertNotIn("ACCEPTED", self.query("hover", 10, 53)["contents"]["value"])
        req = self.command("audit", expect="reader17", bundle=str(bundle))
        self.assertEqual(self.s.receive(req, 420)["result"]["report"]["status"], "AUDITED")
        bundle.write_bytes(b"{}")
        self.assertNotIn("AUDITED", self.query("hover", 10, 53)["contents"]["value"])
        self.s.notify("textDocument/didClose", {"textDocument": self.doc})
        self.open(self.path.read_text())
        self.assertIn("Analysis only", self.query("hover", 10, 53)["contents"]["value"])


class Navigation(unittest.TestCase):
    def test_analysis_command(self):
        def analyze(folder, code, *args):
            p = subprocess.run([ROOT / "bin/entalith", "analyze", "--prepared", PREPARED, *args],
                               cwd=folder, capture_output=True, stdin=subprocess.DEVNULL, timeout=90)
            self.assertEqual(p.returncode, code, p.stderr.decode())
            return p.stdout.decode()

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            paths = [ROOT / "contracts" / f"{name}.ent" for name in ("covered", "stale", "paused")]
            views = json.loads(analyze(work, 1, *paths, "--expect", "reader17", "--json"))
            self.assertEqual([(v["code"], v["state"]) for v in views],
                             [(0, "assembled"), (1, "blocked"), (2, "blocked")])
            self.assertEqual(len({v["goal_sha256"] for v in views}), 1)
            self.assertTrue(all(v["binding"] == "independent" and not v["approved"] for v in views))
            plan = analyze(work, 0, ROOT / "examples/direct.ent", "--expect", "reader17")
            self.assertIn("ASSEMBLED  plan  independent", plan)
            self.assertIn("No proof has been checked", plan)
            self.assertEqual(list(work.iterdir()), [])
            nonascii = work / "unicode.ent"
            nonascii.write_text(contract("covered").replace("left;", "😀;"))
            a = json.loads(analyze(work, 3, nonascii, "--json"))
            b = json.loads(analyze(work, 3, nonascii, "--expect", "reader17", "--json"))
            self.assertEqual(a["issues"], b["issues"])
            self.assertEqual(a["index"], b["index"])
            self.assertFalse(a["approved"] or b["approved"])
            directory = ROOT / "contracts/literals"
            views = json.loads(analyze(work, 3, directory / "Original.ent", directory / "Bank.ent", "--json"))
            self.assertEqual(len(views), 2)
            for view in views:
                self.assertEqual((view["code"], view["state"], view["binding"]), (3, "incomplete", "preview"))
                self.assertIn("requires a project", view["issues"][0]["reason"])
                self.assertFalse(view["approved"])

    def test_native_matches_interpreter(self):
        review = Review.load()
        prepared = Prepared.load(review, PREPARED, installation(None, review))
        if not prepared.native:
            self.skipTest("requires a native installation")
        # Hold the installed sources, catalogue and imported modules fixed.
        # Run Service.lean through lean --run as well as the linked binary.
        native = Analyzer(prepared)
        interpreted = Analyzer(replace(prepared, native=False))
        requests = []
        for name, item in analysis_inputs(review):
            requests.append((name, item.source, None))
            requests.append((name, item.source, item.request(review)))
        requests.extend((name, text, None) for name, text in preview_inputs())

        async def compare():
            try:
                for name, text, selected in requests:
                    actual = await native.query(text, selected)
                    reference = await interpreted.query(text, selected)
                    self.assertEqual(canonical(actual), canonical(reference),
                                     (name, "independent" if selected else "preview"))
                    self.assertEqual(canonical(actual), canonical(await native.query(
                        text, selected, compact=True)), (name, "compact"))
                    self.assertIs(actual["approved"], False)
            finally:
                await asyncio.gather(native.close(), interpreted.close())

        asyncio.run(compare())
        print(f"Native and interpreted analysis agree on {len(requests)} requests", flush=True)

    def test_preview_at_every_indexed_token(self):
        review = Review.load()
        sources = [(name, item.source) for name, item in analysis_inputs(review)]
        sources.extend(preview_inputs())
        worker = Analyzer(Prepared.load(review, PREPARED, installation(None, review)))

        async def inspect():
            count = 0
            try:
                for name, text in sources:
                    with self.subTest(source=name):
                        view = View(text, await worker.query(text))
                        self.assertFalse(view.data["approved"])
                        self.assertEqual(view.data["binding"], "preview")
                        view.symbols()
                        view.diagnostics()
                        for row in view.records.values():
                            for token in row["tokens"]:
                                bounds = view.bounds(token["span"])
                                pos = bounds["start"]
                                self.assertLess(pos["character"], bounds["end"]["character"])
                                item = view.hover(pos, None)
                                if item:
                                    self.assertEqual(item["range"], bounds)
                                    self.assertIn("Analysis only", item["contents"]["value"])
                                view.definition(pos, "document")
                                view.completions(pos)
                                count += 1
            finally:
                await worker.close()
            print(f"Preview navigation at {count} tokens across {len(sources)} inputs", flush=True)

        asyncio.run(inspect())


class Lifetime(unittest.TestCase):
    def test_ticket_fields_and_modes(self):
        c = Context("doc", 1, 3, 4, 5, "verify", "inputs")
        ok = dict(mode="verify", code=0, status="ACCEPTED", approved=True)
        for f in fields(c):
            state = Ledger()
            ticket = state.begin(c)
            value = getattr(c, f.name)
            changed = value + 1 if type(value) is int else value + "x"
            self.assertFalse(state.deliver(ticket, replace(c, **{f.name: changed}), ok), f.name)
            state.invalidate()
            state.begin(c)
            self.assertFalse(state.deliver(ticket, c, ok))
            self.assertTrue(state.deliver(state.ticket, c, ok))
            self.assertFalse(state.deliver(state.ticket, c, ok))
        for bad in [dict(ok, status="TYPED"), dict(ok, mode="check"), dict(ok, status="AUDITED"),
                    dict(ok, code=False), dict(ok, approved=1), dict(ok, code=1)]:
            self.assertFalse(agrees("verify", bad), bad)

    def test_only_matching_steps_display_progress(self):
        step = dict(rule="factor", label="proof", theorem="T.a", arguments=["cert"],
                    result="Result", span={"line": 9}, generated=True)
        node = dict(step, state="assembled")
        report = dict(checked=["Result"], derivation=[step])
        self.assertEqual(progress(node, 0, report), "kernel checked")
        self.assertEqual(progress(node, 0, dict(typed=["Result"], derivation=[step])), "typed only")
        for other in [dict(step, label="other"), dict(step, theorem="T.b"), dict(step, span={"line": 8})]:
            self.assertEqual(progress(node, 0, dict(report, derivation=[other])), "assembled")
        self.assertEqual(progress(node, 0, dict(report, checked=["other"])), "assembled")
        self.assertEqual(progress(dict(node, state="blocked"), 0, report), "blocked")

    def test_launcher_refusals_bind_the_supplied_files(self):
        review = Review.load()
        runner = Runner(review, installation(None, review), None)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            source, goal = home / "edge.ent", home / "goal.json"
            image, packet = home / "changed.wasm", home / "invalid.vproof"
            source.write_text(contract("neighbor"))
            goal.write_bytes((ROOT / "goals/neighbor.json").read_bytes())
            image.write_bytes(neighbor()[:-1])
            packet.write_bytes(b"{}")
            for mode, code in (("verify", 1), ("audit", 3)):
                s = Selection(mode, source, str(goal), image, packet if mode == "audit" else None)
                data = runner.capture(s, source.read_text())
                report = asyncio.run(runner.run(data)).report
                self.assertEqual(report["code"], code)
                self.assertEqual(report["artifact_sha256"], digest(image.read_bytes()))
                self.assertEqual(report["source_sha256"], digest(source.read_bytes()))
                self.assertNotIn("inputs_sha256", report)
                if mode == "audit":
                    self.assertEqual(report["bundle_sha256"], digest(packet.read_bytes()))
                for field in (*data.supplied.hashes(), "goal_sha256", "review_sha256", "lean", "policy"):
                    with self.subTest(mode=mode, field=field), self.assertRaises(ReviewError):
                        runner.compare(data, dict(report, **{field: "different"}))
                for field in ("matched_image", "checked", "artifact_origin"):
                    with self.subTest(extra=field), self.assertRaises(ReviewError):
                        runner.compare(data, dict(report, **{field: "unexpected"}))
            goal.write_bytes(b"{}")
            invalid = runner.capture(s, source.read_text())
            report = asyncio.run(runner.run(invalid)).report
            self.assertEqual(report["code"], 3)
            self.assertNotIn("goal_sha256", report)
            self.assertEqual(report["review_sha256"], review.identity)
            for field in ("reason", "review_sha256", "lean", "policy", "goal_sha256"):
                with self.subTest(field=field), self.assertRaises(ReviewError):
                    runner.compare(invalid, dict(report, **{field: "different"}))

    def test_external_inputs_and_policy(self):
        review = Review.load()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for key in (*review.sources, "review/inputs.toml"):
                dest = folder / key
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / key, dest)
            local = Review.load(folder)
            runner = Runner(local, installation(None, local), None)
            text = contract("neighbor")
            source = folder / "claim.ent"
            source.write_text(text)
            goal = folder / "claim.json"
            goal.write_bytes((ROOT / "goals/neighbor.json").read_bytes())
            image = folder / "app.wasm"
            image.write_bytes(neighbor())
            selection = Selection("verify", source, str(goal), image, None)
            for file in (source, goal, image, folder / "review/inputs.toml",
                         folder / "library/wasm/Trace.lean", folder / "lean-toolchain"):
                data = runner.capture(selection, text)
                self.assertTrue(runner.matches(data, text))
                saved = file.read_bytes()
                if file == goal:
                    changed = saved.replace(b"i32_i32_to_i32", b"other")
                elif file.suffix == ".toml":
                    changed = saved.replace(b"strict-constructive", b"other")
                else:
                    changed = saved[:-1] + b"+"
                file.write_bytes(changed)
                self.assertFalse(runner.matches(data, text))
                # Atomic restoration still represents a new observation.
                replacement = folder / "new"
                replacement.write_bytes(saved)
                os.replace(replacement, file)
                self.assertFalse(runner.matches(data, text))
            data = runner.capture(selection, text)
            image.unlink()
            self.assertFalse(runner.matches(data, text))

    def test_interrupted_preparation_and_default_lookup(self):
        review = Review.load()
        prefix = installation(None, review)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            dest = home / ".cache" / "entalith" / review.identity

            def interrupted(_, stage, *args):
                self.assertFalse(dest.exists())
                (stage / "partial").write_bytes(b"incomplete")
                raise KeyboardInterrupt

            with patch.object(Prepared, "stage", side_effect=interrupted), self.assertRaises(KeyboardInterrupt):
                prepare(review, dest, prefix, None)
            self.assertEqual(list(dest.parent.iterdir()), [])
            dest.mkdir()
            sentinel = dest / "keep"
            sentinel.write_bytes(b"unrelated")
            with self.assertRaises(FileExistsError):
                prepare(review, dest, prefix, None)
            self.assertIsNone(Prepared.find(review, dest, prefix))
            child = subprocess.run([ROOT / "bin/entalith", "analyze", ROOT / "contracts/paused.ent",
                                    "--expect", "reader17", "--lean-prefix", prefix, "--json"],
                                   cwd=home, env=dict(os.environ, HOME=str(home)), capture_output=True,
                                   stdin=subprocess.DEVNULL, timeout=300)
            self.assertEqual(child.returncode, 2, child.stderr.decode())
            self.assertEqual(json.loads(child.stdout)["state"], "blocked")
            self.assertEqual(sentinel.read_bytes(), b"unrelated")
            path = dest / "manifest.json"
            for broken in ("[]", "null", "{}", "{"):
                path.write_text(broken)
                with self.assertRaisesRegex(ReviewError, "invalid analysis manifest"):
                    Prepared.find(review, dest, prefix)
            self.assertIsNone(Prepared.find(review, PREPARED, home))
            with self.assertRaises(ValueError):
                Prepared.load(review, PREPARED, home)
            shutil.copyfile(PREPARED / "manifest.json", path)
            with self.assertRaisesRegex(ReviewError, "differs"):
                Prepared.find(review, dest, home)

    def test_explicit_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            missing = folder / "absent"
            child = subprocess.run(launcher("--prepared", missing), cwd=folder, capture_output=True,
                                   stdin=subprocess.DEVNULL, timeout=30)
            self.assertNotEqual(child.returncode, 0)
            self.assertIn(b"prepare", child.stderr)
            self.assertFalse(missing.exists())
            extra = [] if json.loads((PREPARED / "manifest.json").read_bytes())["upstream"] else [
                "--imports", folder]
            incompatible = subprocess.run(launcher("--prepared", PREPARED, *extra), cwd=folder,
                                          stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            self.assertNotEqual(incompatible.returncode, 0)
            self.assertIn(b"same --imports", incompatible.stderr)
            bad = subprocess.run(launcher(*server_args()), cwd=folder,
                                 input=b"Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}",
                                 capture_output=True, timeout=90)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"Content-Length", bad.stderr)
            review = Review.load()
            shutil.copyfile(PREPARED / "manifest.json", folder / "manifest.json")
            with self.assertRaises(ReviewError):
                Prepared.load(review, folder, installation(None, review))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path)
    parser.add_argument("--imports", type=Path)
    args, rest = parser.parse_known_args()
    IMPORTS = args.imports.resolve() if args.imports else None
    PREPARED = args.prepared.resolve()
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
