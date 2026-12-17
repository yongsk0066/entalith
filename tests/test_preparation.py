"""Exercise a private reviewer installation and the unchanged source route."""
from __future__ import annotations

from dataclasses import replace
import itertools
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from preparation.request import Refusal, Request, single
from preparation.store import HOST, Context, Installation, Replay, host_identity, prepare, product, recipe
from replay import PLAN_LIMIT, Review, ReviewError, installation

APP = ROOT / "experiments/application"


def command(*args, code=0):
    result = subprocess.run(args, capture_output=True, timeout=300)
    if result.returncode != code:
        raise AssertionError((args, result.returncode, result.stderr[-800:], result.stdout[:800]))
    reply = json.loads(result.stdout)
    if reply["code"] != code or (code and reply["approved"]):
        raise AssertionError(reply)
    return reply


def writable(folder):
    for root, _, _ in os.walk(folder):
        Path(root).chmod(0o700)


class Acquisition(unittest.TestCase):
    """These errors precede compilation. No successful installation is needed to exercise them."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.routes = [(ROOT / "bin/entalith", ["--json"]),
                       (ROOT / "bin/entalith-prepared", ["--review", Review.load().identity,
                        "--build", self.home / "unused", "--pin", "0"*64])]
        self.src = APP / "submissions/join-ent-base/proof.ent"
        self.goal = APP / "join/base/goal.json"

    def test_host_inventory(self):
        review = Review.load()
        baseline = host_identity(review)
        inventory = "review/preparation.sha256"
        for name in (*HOST, inventory):
            path = self.home / name
            path.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        with patch("preparation.store.ROOT", self.home):
            self.assertEqual(host_identity(review), baseline)
            for name in HOST:
                path = self.home / name
                raw = path.read_bytes()
                path.write_bytes(raw + b"\n")
                with self.subTest(name=name), self.assertRaisesRegex(ReviewError, "preparation inventory"):
                    Context.select(review, self.home, ("observation",), None)
                path.write_bytes(raw)
            path = self.home / inventory
            first, *rest = path.read_bytes().splitlines(keepends=True)
            bad = first.replace(review.identity.encode("ascii"), b"0"*64)
            for lines in ([bad, *rest], [first, *rest[:-1]], [first, *rest, rest[0]], [first, *reversed(rest)]):
                path.write_bytes(b"".join(lines))
                with self.assertRaisesRegex(ReviewError, "preparation inventory"):
                    host_identity(review)
            path.unlink()
            path.symlink_to(ROOT / inventory)
            with self.assertRaises((ValueError, ReviewError, OSError)):
                host_identity(review)

    def test_incomplete_attempts(self):
        missing = self.home / "missing"
        invalid = self.home / "malformed.json"
        invalid.write_bytes(b"{")
        bad = self.home / "encoding.ent"
        bad.write_bytes(b"\xff")
        large = self.home / "large.ent"
        large.write_bytes(b"x" * (PLAN_LIMIT + 1))
        occupied = self.home / "existing.vproof"
        occupied.write_bytes(b"retain")
        for mode, src, goal, extra in (
            ("verify", missing, self.goal, []),
            ("verify", self.src, missing.with_suffix(".json"), []),
            ("verify", self.src, self.goal, ["--artifact", missing]),
            ("audit", missing, self.goal, []),
            ("verify", missing, invalid, []),
            ("verify", self.src, invalid, []),
            ("verify", self.src, self.goal, ["--claim", "preserve", "--previous-expect", invalid]),
            ("verify", large, self.goal, []),
            ("verify", self.home, self.goal, []),
            ("verify", bad, self.goal, []),
            ("verify", self.src, self.goal, ["--bundle", occupied]),
            ("verify", self.src, self.goal, ["--bundle", missing / "out.vproof"]),
            ("project", ROOT / "contracts/board/project.json", ROOT / "goals/board/roots.json",
             ["--bundle", occupied]),
        ):
            with self.subTest(mode=mode, src=src, goal=goal, extra=extra):
                clean, prepared = [command(cli, mode, src, "--expect", goal, *extra, *flags, code=3)
                                   for cli, flags in self.routes]
                self.assertEqual(prepared, clean)
                self.assertIn("review_sha256", prepared)
        self.assertEqual(occupied.read_bytes(), b"retain")
        self.assertFalse(missing.exists())

    def test_acquisition_order(self):
        # Compare just the boundary before any packet decoding or compilation.
        # A successful read here says nothing about the bytes being valid evidence.
        with patch.object(sys, "path", sys.path.copy()):
            reference = run_path(str(ROOT / "bin/entalith"))
        review = Review.load()
        absent = self.home / "absent.json"
        bad = self.home / "invalid.json"
        bad.write_bytes(b"{")
        packet = self.home / "input.vproof"
        packet.write_bytes(b"opaque bytes")
        selectors = (self.goal, bad, absent)
        options = [(None, x) for x in (None, self.src, absent)] + [(p, None) for p in selectors]
        roles = [("verify", p, None) for p in (self.src, absent, self.home)]
        roles.extend(("audit", p, s) for p in (packet, absent) for s in (None, self.src, absent))

        def clean(args):
            goal = files = None
            first = SimpleNamespace(command=args.command, inputs=(args.input,), source=args.source,
                                    expect=str(args.expect), artifact=args.artifact, claim=args.claim,
                                    previous_expect=str(args.previous_expect) if args.claim else None)
            try:
                goal = reference["selected"](review, first)
                files = reference["files_for"](first)
                return goal, files
            except reference["FAILURES"] as exc:
                return reference["failure_report"](exc, review, args.command, goal, files)

        completed = refused = 0
        for expect, (previous, image), (mode, value, src) in itertools.product(selectors, options, roles):
            args = SimpleNamespace(command=mode, audit=mode == "audit", input=value, source=src, expect=expect,
                                   artifact=image, claim="preserve" if previous else None, previous_expect=previous)
            with self.subTest(args=args):
                try:
                    goal, supplied, _, _ = single(args, review, src if args.audit else value)
                    result = (goal, supplied)
                    completed += 1
                except Refusal as exc:
                    result = exc.report
                    refused += 1
                self.assertEqual(result, clean(args))
        self.assertEqual((completed, refused), (9, 153))

    def test_incompatible_flags(self):
        for extra in (["--claim", "preserve"], ["--claim", "conflict", "--artifact", self.src]):
            for cli, flags in self.routes:
                result = subprocess.run([cli, "verify", self.src, "--expect", self.goal, *extra, *flags],
                                        capture_output=True, timeout=30)
                self.assertEqual((result.returncode, result.stdout), (3, b""))
                self.assertIn(b"previous-expect only for preserve", result.stderr)


class Prepared(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.home = Path(tmp.name)
        cls.addClassCleanup(tmp.cleanup)
        cls.addClassCleanup(writable, cls.home)
        cls.review = Review.load()
        cls.prefix = installation(None, cls.review)
        cls.build = cls.home / "modules"
        cls.ctx = Context.select(cls.review, cls.prefix, ("observation", "change", "project"), None)
        cls.pin = prepare(cls.ctx, cls.build)
        cls.cli = [ROOT / "bin/entalith-prepared"]
        cls.options = ["--review", cls.review.identity, "--pin", cls.pin, "--build", cls.build,
                       "--profiles", ",".join(cls.ctx.profiles)]

    def test_products(self):
        def load():
            return Installation.load(self.build, self.ctx, self.pin)
        installed = load()
        for change in (dict(runtime_hash="0"*64), dict(host=[]), dict(profiles=("change",)),
                       dict(drivers={}), dict(sources=dict(reversed(list(self.ctx.sources.items()))))):
            with self.assertRaises(ReviewError):
                Installation.load(self.build, replace(self.ctx, **change), self.pin)
        with self.assertRaises(ReviewError):
            Installation.load(self.build, self.ctx, "1"*64)
        with self.assertRaises(FileExistsError):
            prepare(self.ctx, self.build)
        file = self.build / product(self.ctx.products[0])
        raw = file.read_bytes()
        file.chmod(0o600)
        with self.assertRaises(ReviewError):
            load()
        file.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        file.chmod(0o400)
        with self.assertRaisesRegex(ReviewError, "context"):
            load()
        file.chmod(0o600)
        file.write_bytes(raw)
        file.chmod(0o400)
        with self.assertRaises(ReviewError):
            installed.check()
        outside = self.home / "copy"
        file.parent.chmod(0o700)
        file.rename(outside)
        file.symlink_to(outside)
        file.parent.chmod(0o500)
        with self.assertRaises((OSError, ReviewError)):
            load()
        file.parent.chmod(0o700)
        file.unlink()
        file.hardlink_to(outside)
        file.parent.chmod(0o500)
        with self.assertRaises(ReviewError):
            load()
        outside.unlink()
        self.build.chmod(0o700)
        extra = self.build / "unapproved.olean"
        extra.write_bytes(raw)
        self.build.chmod(0o500)
        with self.assertRaises(ReviewError):
            load()
        self.build.chmod(0o700)
        extra.unlink()
        self.build.chmod(0o500)
        load().check()
        # A copy, even byte-for-byte, is a different installation.
        relocated = self.home / "relocated"
        shutil.copytree(self.build, relocated)
        with self.assertRaises(ReviewError):
            Installation.load(relocated, self.ctx, self.pin)
        unissued = self.home / "partial"
        with patch("preparation.store.Workspace.compile", side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                prepare(self.ctx, unissued)
        with self.assertRaises((OSError, ReviewError)):
            Installation.load(unissued, self.ctx, self.pin)
        load().check()

    def test_library_selection(self):
        # Even an identical import closure does not authorize the other subject.
        drivers, _, _ = recipe(self.review, ("wasm", "sampling"), None)
        driver = "language.Main"
        self.assertEqual(set(drivers[driver]), {"library.wasm.Trace", "library.sampling.Contract"})
        self.assertEqual(drivers[driver]["library.wasm.Trace"],
                         drivers[driver]["library.sampling.Contract"])
        ctx = Context.select(self.review, self.prefix, ("wasm",), None)
        build = self.home / "wasm"
        installed = Installation.load(build, ctx, prepare(ctx, build))
        # Simulate a dispatch asking for a different library before staging any file.
        work = self.home / "dispatch"
        work.mkdir()
        workspace = Replay(installed, work)
        with self.assertRaisesRegex(ReviewError, "library outside"):
            workspace.run_driver(driver, [{}], "library.sampling.Contract")
        self.assertFalse(workspace.count)
        self.assertFalse(any(workspace.work.iterdir()))
        from experiments.sampling.fixtures import image
        binary = self.home / "fixture.wasm"
        binary.write_bytes(image())
        target = self.home / "outside.vproof"
        result = command(*self.cli, "verify", ROOT / "contracts/sampling/early.ent",
                         "--artifact", binary, "--expect", ROOT / "goals/sampling/reader.json",
                         "--review", self.review.identity, "--build", build,
                         "--pin", installed.pin, "--profiles", "wasm", "--bundle", target, code=3)
        self.assertIn("library outside", result["reason"])
        self.assertFalse(target.exists())

    def test_snapshot(self):
        src = self.home / "source.ent"
        src.write_bytes((APP / "submissions/join-ent-base/proof.ent").read_bytes())
        out = self.home / "changed.vproof"
        args = SimpleNamespace(command="verify", audit=False, project=False, input=src, bundle=out, artifact=None,
                               expect=APP / "join/base/goal.json", claim=None, previous_expect=None)
        installed = Installation.load(self.build, self.ctx, self.pin)
        request = Request.read(args, self.review)
        original_goal = args.expect
        args.expect = self.home / "question"
        args.expect.write_bytes(original_goal.read_bytes())
        with self.assertRaisesRegex(ValueError, "goal .json"):
            Request.read(args, self.review)
        args.expect = original_goal
        args.claim = "conflict"
        self.assertNotEqual(request.identity, Request.read(args, self.review).identity)
        with self.assertRaisesRegex(ReviewError, "request bytes"):
            request.check(args, self.review)
        args.claim = None
        args.bundle = self.home / "other.vproof"
        with self.assertRaisesRegex(ReviewError, "request bytes"):
            request.check(args, self.review)
        args.bundle = out
        original = Replay.invoke

        def changed(workspace, *values):
            data = original(workspace, *values)
            old = src.read_bytes()
            src.write_bytes(old + b" ")
            src.write_bytes(old)
            return data

        with patch.object(Replay, "invoke", changed):
            with self.assertRaisesRegex(ReviewError, "request bytes"):
                request.execute(args, installed)
        self.assertFalse(out.exists())
        request = Request.read(args, self.review)
        src.chmod(0o000)
        with self.assertRaises((ReviewError, OSError)):
            request.check(args, self.review)
        src.chmod(0o600)
        with self.assertRaises(ReviewError):
            request.check(args, self.review)

    def test_project_read_refusals(self):
        goals = ROOT / "goals/board/roots.json"
        source = ROOT / "contracts/board/project.json"
        private = self.home / "partial-input"
        private.mkdir()
        unselected = private / "outside.json"
        unselected.write_text(source.read_text("ascii").replace('"Board"', '"Unselected"'), "ascii")
        malformed = private / "malformed.json"
        malformed.write_bytes(b"{")
        missing = private / "project.json"
        missing.write_bytes(source.read_bytes())
        invalid = private / "malformed.vproof"
        invalid.write_bytes(b"{")
        for path, code, extra in ((unselected, 1, ()), (malformed, 3, ()), (missing, 3, ()),
                                  (source, 3, ("--reuse", invalid))):
            with self.subTest(path=path):
                dst = private / "unissued.vproof"
                args = ["project", path, "--expect", goals, "--bundle", dst, *extra]
                expected = command(ROOT / "bin/entalith", *args, "--json", code=code)
                restored = command(*self.cli, *args, *self.options, code=code)
                self.assertEqual(restored, expected)
                self.assertIn("manifest_sha256", restored)
                self.assertIn("selection_sha256", restored)
                self.assertEqual("reuse_sha256" in restored, bool(extra))
                self.assertFalse(dst.exists())

    def test_fresh_reconstruction(self):
        source = APP / "submissions/join-ent-base/proof.ent"
        tests = [
            ("verify", source, APP / "join/base/goal.json", 0),
            ("verify", source, APP / "join/one/goal.json", 1),
            ("verify", ROOT / "contracts/changes/join-repair.ent", APP / "join/one/goal.json", 2),
            ("project", ROOT / "contracts/board/project.json", ROOT / "goals/board/roots.json", 0),
        ]
        for i, (mode, src, goal, code) in enumerate(tests):
            a, b = (self.home / f"{i}-{side}.vproof" for side in ("reference", "prepared"))
            options = [mode, src, "--expect", goal]
            expected = command(ROOT / "bin/entalith", *options, "--json", "--bundle", a, code=code)
            actual = command(*self.cli, *options, *self.options, "--bundle", b, code=code)
            self.assertEqual(expected, actual)
            if code:
                self.assertFalse(a.exists() or b.exists())
                continue
            self.assertEqual(a.read_bytes(), b.read_bytes())
            audit = "audit" if mode == "verify" else "audit-project"
            common = ["--source", src, "--expect", goal]
            left = command(ROOT / "bin/entalith", audit, b, *common, "--json")
            right = command(*self.cli, audit, a, *common, *self.options)
            self.assertEqual(left, right)
            self.assertEqual(right["status"], "AUDITED")
            broken = self.home / "modified.vproof"
            broken.write_bytes(a.read_bytes() + b" ")
            refused = command(*self.cli, audit, broken, *common, *self.options, code=1)
            clean = command(ROOT / "bin/entalith", audit, broken, *common, "--json", code=1)
            self.assertEqual(clean, refused)
            self.assertIn("canonical fresh replay", refused["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
