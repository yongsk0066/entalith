"""Private build lifetime, refusal, framing and independent offline audit."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/wasm")]
from evidence import Packet, Submission, pack, run
from frontend import catalogue
from goals import Goal, canonical
from images import neighbor
from replay import ImportsRequired, Review, ReviewError, Workspace, digest, installation
from review_session import ReviewSession, _inspect


class Integrity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.work = self.root / "products"
        self.work.mkdir()
        self.expected = {Path("tree/A.olean"): b"first", Path("B.olean"): b"second"}
        for path, data in self.expected.items():
            dest = self.work / path
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(data)

    def test_inventory(self):
        a, b = (self.work / p for p in self.expected)
        a.write_bytes(b"other")
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)
        a.write_bytes(self.expected[Path("tree/A.olean")])
        alias = self.root / "alias"
        alias.hardlink_to(b)
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)
        alias.unlink()
        b.unlink()
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)

    def test_no_surplus_or_redirection(self):
        b = self.work / "B.olean"
        b.replace(self.root / "other")
        b.symlink_to(self.root / "other")
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)
        b.unlink()
        (self.root / "other").replace(b)
        (self.work / "manifest.json").write_text("{}")
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)

    def test_replacing_both_products_and_manifest_cannot_authorize(self):
        # No hash received from disk is authoritative, even for matching bytes.
        for path, data in self.expected.items():
            (self.work / path).write_bytes(data[::-1])
        (self.work / "manifest.json").write_text(json.dumps(
            {str(path): digest(data[::-1]) for path, data in self.expected.items()}))
        with self.assertRaises(ReviewError):
            _inspect(self.work, self.expected, freeze=True)

    def test_read_only_lifetime(self):
        before = _inspect(self.work, self.expected, freeze=True)
        self.assertEqual(_inspect(self.work, self.expected, freeze=False), before)
        self.work.chmod(0o700)
        b = self.work / "B.olean"
        b.rename(self.root / "old")
        b.write_bytes(b"second")
        b.chmod(0o400)
        self.work.chmod(0o500)
        self.assertNotEqual(_inspect(self.work, self.expected, freeze=False), before)

    def test_poison(self):
        review = Review.load()
        session = ReviewSession(review, installation(None, review))
        with session.request():
            with self.assertRaisesRegex(ReviewError, "busy"):
                with session.request():
                    self.fail("two requests share one store")
        session._modules["unrelated"] = b"foreign"
        with self.assertRaisesRegex(ReviewError, "inventory"):
            with session.request():
                self.fail("unexpected invocation")
        self.assertTrue(session.closed)
        self.assertFalse(session._modules)
        with self.assertRaisesRegex(ReviewError, "closed"):
            with session.request():
                self.fail("retired session reused")

    def test_changed_review_or_toolchain(self):
        review = Review.load()
        prefix = installation(None, review)
        for target in ("review_session._toolchain", "review_session.Review.load"):
            session = ReviewSession(review, prefix)
            with self.subTest(target=target), patch(target, return_value=None):
                with self.assertRaises(ReviewError):
                    with session.request():
                        self.fail("changed inputs accepted")
                self.assertTrue(session.closed)

    def test_one_search_directory(self):
        review = Review.load()
        with self.assertRaisesRegex(ReviewError, "single directories"):
            Workspace(review, self.root / f"a{os.pathsep}b", installed=installation(None, review))

    def test_build_time_disagreement_discards_results(self):
        review = Review.load()
        item = Submission(Goal.select(review, "reader17"), (ROOT / "contracts/covered.ent").read_text())
        session = ReviewSession(review, installation(None, review))
        original = Workspace.invoke

        def replace(ws, *args):
            reply = original(ws, *args)
            self.assertEqual(reply[0]["report"]["code"], 0)
            path = ws.work / "proofs/Reader.olean"
            path.chmod(0o600)
            path.write_bytes(b"changed")
            return reply

        with self.assertRaises(ReviewError), patch.object(Workspace, "invoke", replace):
            with session.request() as ws:
                run(ws, [item])
        self.assertFalse(ws.work.exists())
        self.assertTrue(session.closed)
        self.assertFalse(session._modules)


class Client(unittest.TestCase):
    @staticmethod
    def install(review, root):
        """Copy only the reviewer's locked sources. Do not give this tree to the issuer."""
        for name in (*review.sources, "review/inputs.toml"):
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / name).read_bytes())
        return [sys.executable, "-ISB", root / "bin/entalith"]

    def test_command_framing(self):
        # Use a missing source to distinguish a complete frame from a decoder
        # error without needing a Lean build.
        cmd = canonical(dict(source="missing.ent", expect="reader17"))
        full = cmd.ljust(16_383, b" ")
        entries = [
            full + b"\n", full + b"\r\n", full + b" " * 65_536 + b"\n",
            b'{"expect":"reader17","source":"a\\u0000b"}\n',
            b'{"expect":"reader17","source":"\\ud800"}\n',
            b"[" * 2000 + b"]" * 2000 + b"\n", cmd,
        ]
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([ROOT / "bin/entalith", "session", "--json"], cwd=tmp,
                               input=b"".join(entries), capture_output=True, timeout=60)
        self.assertEqual(p.returncode, 3, p.stderr)
        rows = list(map(json.loads, p.stdout.splitlines()))
        self.assertEqual([r["sequence"] for r in rows], list(range(1, len(entries)+1)))
        self.assertTrue(all(not r["closed"] and r["build"] is None and r["report"]["code"] == 3
                            and r["report"]["approved"] is False for r in rows))
        reasons = [r["report"]["reason"] for r in rows]
        self.assertEqual(reasons[0], reasons[-1])
        self.assertIn("expected a regular plan file", reasons[0])
        self.assertEqual(reasons[1:3], ["session command exceeds 16384 bytes"] * 2)
        self.assertIn("without NUL", reasons[3])
        # Recursive and iterative JSON readers can fail at different points.
        self.assertIn(reasons[5], ("JSON nesting limit exceeded", "expected a JSON object"))

    def test_review_change_is_terminal(self):
        """Synchronize on a reply, then change a locked input before the next command."""
        review = Review.load()
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            proc = subprocess.Popen([*self.install(review, cwd), "session", "--json"],
                                    cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            with proc:
                proc.stdin.write(b"{}\n")
                proc.stdin.flush()
                first = json.loads(proc.stdout.readline())
                self.assertFalse(first["closed"])
                self.assertEqual(first["report"]["status"], "INVALID")
                path = cwd / "proofs/Reader.lean"
                path.write_bytes(path.read_bytes() + b"\n")
                cmd = dict(expect="reader17", source=str(ROOT / "contracts/covered.ent"), bundle="a.vproof")
                output, _ = proc.communicate((canonical(cmd) + b"\n") * 2, timeout=90)
                self.assertEqual(proc.returncode, 3)  # includes the first invalid command
                last, = map(json.loads, output.splitlines())
                self.assertEqual(last["sequence"], 2)
                self.assertTrue(last["closed"])
                self.assertIsNone(last["build"])
                self.assertEqual(last["report"]["status"], "REJECTED")
                self.assertIn("reviewed input changed: proofs/Reader.lean", last["report"]["reason"])
                self.assertFalse((cwd / "a.vproof").exists())

    def test_catalogue_checks_transitive_imports(self):
        reviewed = Review.load()
        local = {r["target"] for r in catalogue(reviewed, upstream=False)}
        complete = {r["target"] for r in catalogue(reviewed, upstream=True)}
        self.assertEqual(complete, reviewed.challenges.keys())
        self.assertEqual(complete - local, {"graph", "net", "qristal17"})
        for name in complete - local:
            root = reviewed.challenges[name]["module"]
            with self.subTest(name=name):
                with self.assertRaises(ImportsRequired):
                    reviewed.resolve(root)
                with self.assertRaisesRegex(ReviewError, "reviewed input changed"):
                    reviewed.resolve(root, upstream=lambda _: b"")

    def test_optional_import_boundary(self):
        local = dict(source=str(ROOT / "contracts/covered.ent"), expect="reader17")
        external = dict(source=str(ROOT / "contracts/upstream.ent"), expect="qristal17",
                        bundle="upstream.vproof")
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)

            def review(commands, *args):
                p = subprocess.run([ROOT / "bin/entalith", "session", "--json", *args],
                                   cwd=cwd, capture_output=True, timeout=240,
                                   input=b"".join(canonical(cmd) + b"\n" for cmd in commands))
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertFalse((cwd / "upstream.vproof").exists())
                return list(map(json.loads, p.stdout.splitlines()))

            first, absent, last = review([local, external, local])
            self.assertTrue(first["report"]["approved"])
            self.assertEqual(absent["report"]["status"], "INVALID")
            self.assertIn("requires --imports", absent["report"]["reason"])
            self.assertFalse(absent["closed"])
            self.assertIsNone(absent["build"])
            self.assertEqual(last["report"], first["report"])
            self.assertEqual(last["build"]["restored"], first["build"]["compiled"])
            # A configured directory is part of the trusted build.
            missing, = review([external, local], "--imports", cwd)
            self.assertTrue(missing["closed"])
            self.assertIsNone(missing["build"])
            self.assertIn("regular import file", missing["report"]["reason"])

    def test_session(self):
        review = Review.load()
        with tempfile.TemporaryDirectory(prefix="review space ") as tmp:
            cwd = Path(tmp)
            (cwd / "lakefile.lean").write_text('import Lake\n#eval IO.FS.writeFile "ran" "bad"')
            (cwd / "proofs").mkdir()
            (cwd / "proofs/Reader.olean").write_bytes(b"not a reviewed module")
            reader = (ROOT / "contracts/covered.ent").read_text()
            path = cwd / "판독.ent"
            path.write_text(reader)
            base = dict(source=path.name, expect="reader17")
            image = cwd / "neighbor.wasm"
            image.write_bytes(neighbor())
            trace = dict(source=str(ROOT / "contracts/neighbor.ent"),
                         expect=str(ROOT / "goals/neighbor.json"), artifact=image.name)
            commands = [
                dict(base, bundle="a.vproof"),
                dict(base, bundle="a.vproof"),
                dict(base, mode="check"),
                dict(base, mode="audit"),
                dict(base, source=str(ROOT / "contracts/paused.ent")),
                dict(base, source=str(ROOT / "contracts/stale.ent"), bundle="bad.vproof"),
                dict(base, prepared="."),
                dict(base, mode="check", bundle="invalid.vproof"),
                trace,
                dict(base, bundle="b.vproof"),
            ]
            records = [json.dumps(x, ensure_ascii=False).encode() for x in commands]
            records += [b'{"source":"a","source":"b","expect":"reader17"}', b"x"*17_000, b"\xff", records[2]]
            env = dict(os.environ, LEAN_PATH=str(cwd), LEAN_SRC_PATH=str(cwd), PYTHONPATH=str(cwd))
            cmd = [ROOT / "bin/entalith"]

            def cli(*args, data=None):
                return subprocess.run([*cmd, *args], input=data, cwd=cwd, env=env, timeout=360,
                                      capture_output=True)

            proc = cli("session", "--json", data=b"\n".join(records)+b"\n")
            self.assertEqual(proc.returncode, 3, proc.stderr)
            rows = [json.loads(line) for line in proc.stdout.splitlines()]
            self.assertEqual([r["sequence"] for r in rows], list(range(1, len(records)+1)))
            self.assertFalse(any(r["closed"] for r in rows))
            self.assertEqual([r["report"]["status"] for r in rows],
                             ["ACCEPTED", "INVALID", "TYPED", "INVALID", "OPEN", "REJECTED",
                              "INVALID", "INVALID", "ACCEPTED", "ACCEPTED", "INVALID",
                              "INVALID", "INVALID", "TYPED"])
            self.assertEqual([i for i, r in enumerate(rows) if r["report"]["approved"]], [0, 8, 9])
            self.assertFalse(rows[0]["build"]["restored"])
            self.assertEqual(rows[0]["build"]["compiled"], rows[2]["build"]["restored"])
            self.assertNotIn("proofs.Reader", rows[8]["build"]["restored"])
            self.assertEqual(rows[0]["report"], rows[9]["report"])
            for name in ("bad.vproof", "invalid.vproof", "ran"):
                self.assertFalse((cwd / name).exists())
            cold = cli("verify", path, "--expect", "reader17", "--bundle", "clean.vproof", "--json")
            self.assertEqual(cold.returncode, 0, cold.stderr)
            self.assertEqual(canonical(json.loads(cold.stdout)), canonical(rows[0]["report"]))
            packet = (cwd / "clean.vproof").read_bytes()
            self.assertEqual(packet, (cwd / "a.vproof").read_bytes())
            self.assertEqual(packet, (cwd / "b.vproof").read_bytes())
            # The issuer is gone. A separate recipient has no Git metadata,
            # examples, editor, prepared modules or other outputs of the issuer.
            with tempfile.TemporaryDirectory() as other:
                recipient = Path(other)
                auditor = self.install(review, recipient / "review")
                (recipient / "received.vproof").write_bytes(packet)
                (recipient / "source.ent").write_text(reader)
                audit = subprocess.run([*auditor, "audit", "received.vproof", "--expect", "reader17",
                                        "--source", "source.ent", "--json"], cwd=recipient,
                                       capture_output=True, timeout=360, stdin=subprocess.DEVNULL)
            self.assertEqual(audit.returncode, 0, audit.stderr)
            expected = dict(rows[0]["report"], status="AUDITED", mode="audit")
            self.assertEqual(canonical(json.loads(audit.stdout)), canonical(expected))
            self.assertEqual(cli("session", "--prepared", ".").returncode, 3)
            with self.assertRaises(ReviewError):
                Packet.read(review, Goal.select(review, "reader17"), packet, source=reader+" ")
            with self.assertRaises(ValueError):
                pack(Submission(Goal.select(review, "reader17"), reader), rows[2]["report"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
