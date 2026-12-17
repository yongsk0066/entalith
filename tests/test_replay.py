"""Exercise approval, premise failures and import controls in fresh build directories."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
import affine_oracle
import protocol_oracle

sys.path.insert(0, str(ROOT / "tools"))
from replay import (
    ARTIFACT_LIMIT, PLAN_LIMIT, Review, ReviewError, Workspace, bounded_read, call,
    imports, read_plan, render,
)

CHECKOUT = None
REPORT = None
INDIVIDUAL = False


def example(name):
    return read_plan(ROOT / "examples" / f"{name}.ent")


def public_examples():
    for path in sorted((ROOT / "examples").glob("*.ent")):
        optional = path.stem in {"graph", "net", "upstream"}
        if CHECKOUT is not None or not optional:
            yield path, optional


def validation_rows(batch, named, roots, reachable):
    """The published measurements must match the reports we actually checked."""
    counts = Counter(report["code"] for report in batch.values())
    label = "With Qristal" if CHECKOUT is not None else "Local"
    yield (f"| {label} | {len(batch)} | {counts[0]} | {counts[1]} | {counts[2]} | {counts[3]} "
           f"| {named:,} | {roots:,} | {reachable:,} |")
    for path, _ in public_examples():
        row = batch[path.stem]
        result = ("Accepted", "Rejected", "Open", "Invalid")[row["code"]]
        rules, statement, total = (len(row[k]) for k in ("used", "statement", "dependencies"))
        axioms = ", ".join(row["axioms"]) or "None"
        yield (f"| [{path.stem}](../examples/{path.name}) | `{row['goal']}` | {result} "
               f"| {rules} | {statement:,} | {total:,} | {axioms} |")


class ReviewTests(unittest.TestCase):
    def test_driver_imports(self):
        """Check ordinary imports, including those inside individual CLI commands."""
        review = Review.load()
        allowed = {
            "tools/replay.py": {"profiles"},
            "tools/goals.py": {"replay"},
            "tools/evidence.py": {"replay", "goals"},
            "tools/profiles.py": set(),
            "tools/frontend.py": {"replay", "goals"},
            "tools/review_session.py": {"replay"},
            "tools/project_files.py": {"replay", "goals", "codebook", "address"},
            "tools/codebook.py": {"goals"},
            "tools/address.py": {"goals"},
            "tools/project_packet.py": {"replay", "goals", "project_files"},
            "tools/project_report.py": {"replay", "goals", "evidence", "project_files"},
            "tools/projects.py": {"replay", "project_files", "project_packet", "project_report"},
            "bin/entalith": {"replay", "goals", "evidence", "frontend", "review_session", "projects"},
        }
        self.assertEqual(set(allowed), {p for p in review.sources
                                        if p.endswith(".py") or p.startswith("bin/")})
        for file, local in allowed.items():
            with self.subTest(driver=file):
                modules = set()
                for node in ast.walk(ast.parse(review.sources[file], filename=file)):
                    if isinstance(node, ast.Import):
                        modules.update(alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom):
                        self.assertEqual(node.level, 0, "expected absolute driver imports")
                        modules.add(node.module)
                self.assertEqual({m for m in modules if m.split(".")[0] not in sys.stdlib_module_names},
                                 local, "update the reviewed driver dependency graph")
                for module in modules - local:
                    name = module.split(".")[0]
                    self.assertIn(name, sys.stdlib_module_names, f"unexpected import {module}")
                    # The CLI prepends tools/. The language server also prepends ROOT.
                    for base in (ROOT / "tools", ROOT):
                        self.assertFalse((base / f"{name}.py").exists(), name)
                        self.assertFalse((base / name / "__init__.py").exists(), name)

        # Keep the proof-graph inventory precise as the launcher evolves.
        from project_packet import HOST
        pending, seen = ["tools/projects.py"], set()
        while pending:
            path = pending.pop()
            if path not in seen:
                seen.add(path)
                pending.extend(f"tools/{module}.py" for module in allowed[path])
        self.assertEqual(HOST, seen)

    def test_review_layers(self):
        review = Review.load()
        # The Core cannot import a target. A review can use a library but
        # cannot import a candidate proof. The auditor knows no application.
        upstream = set(review.lock["qristal"]["modules"])
        allowed = {
            "Entalith": {"Entalith", "Init"},
            "encoding": {"encoding", "Init"},
            "library": {"Entalith", "encoding", "library", "Init", "Std"},
            "adapters": {"Entalith", "encoding", "library", "adapters", "Init", "Std", *upstream},
            "review": {"Entalith", "encoding", "library", "review", "Init", "Std", *upstream},
            "proofs": {"Entalith", "encoding", "library", "adapters", "review", "proofs",
                       "Init", "Std", *upstream},
            "audit": {"audit", "encoding", "Init", "Std", "Lean"},
            "language": {"language", "audit", "library", "Init", "Std", "Lean"},
        }
        files = sorted(f for f in review.sources if f.endswith(".lean"))
        tree = {str(p.relative_to(ROOT)) for layer in allowed
                for p in (ROOT / layer).rglob("*.lean")}
        self.assertEqual(set(files), tree | {"Entalith.lean"})
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(review, Path(tmp))
            raw = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                        "--run", "tests/Imports.lean", *files], ROOT, ws.env)
        for file, line in zip(files, raw.splitlines(), strict=True):
            with self.subTest(module=file):
                actual = json.loads(line)
                self.assertEqual(actual, imports(review.sources[file]))
                layer = file.removesuffix(".lean").split("/")[0]
                for name in actual:
                    self.assertIn(name.split(".")[0], allowed[layer])
                    if name.split(".")[0] not in ("Init", "Std", "Lean") and name not in upstream:
                        self.assertIn(name.replace(".", "/") + ".lean", review.sources)

    def test_pinned_helper_and_challenge(self):
        original = Review.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for file in [*original.sources, "review/inputs.toml"]:
                (root / file).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / file, root / file)
            self.assertEqual(Review.load(root).identity, original.identity)
            for file, old, new in [
                ("review/Protocol.lean", "newer = s.newer", "True"),
                ("review/Protocol.lean", "value = expected newer job", "True"),
                ("review/Publication.lean", "CoveredBy s .zero w", "True"),
                ("library/wasm/Module.lean", "init m.pages m.base m.length", "init 17 1048576 768"),
                ("review/Product.lean", "invoke code m 22", "invoke code m 21"),
                ("encoding/Grammar.lean", "drop src n = r", "True"),
                ("library/wasm/Execution.lean", "cost ≤ fuel", "cost < fuel"),
                ("review/Invocation.lean", "cell ≤ i", "Layout.expBase ≤ i"),
                ("library/wasm/Branch.lean", "| none => False", "| none => True"),
                ("library/wasm/Decode.lean", "if extra then pure .l2 else reject", "pure .l2"),
                ("library/wasm/Trace.lean", "observe want (invoke", "observe none (invoke"),
                ("library/wasm/Resume.lean", "s.build = build", "True"),
                ("language/Invocation.lean", "actual != want", "false"),
                ("library/wasm/Linear.lean", "add u.bias v.bias", "u.bias"),
                ("library/sampling/Program.lean", "v.bias.val % 512 = 510", "True"),
                ("library/search/Decision.lean", "!permits out f a", "false"),
                ("library/search/Scheduler.lean", "c.credit - 1", "c.credit"),
                ("library/sampling/Contract.lean", "w.epoch = q.epoch", "True"),
                ("language/Sampling.lean", "w.taps != want.taps", "false"),
                ("language/SamplingTerms.lean", "mkRawNatLit g.budget", "mkRawNatLit 42"),
                ("tools/goals.py", "digest(artifact) !=", "digest(artifact) =="),
                ("library/wasm/Machine.lean", "off.val + x.val", "(off.val + x.val) % (2^32)"),
                ("review/Reader.lean", ".twin => 0x00", ".twin => 0x11"),
                ("review/challenges.toml", "Reader.GlobalBytes", "Reader.Left"),
                ("review/profiles.toml", "language.ProjectMain", "language.Main"),
                ("proofs/Reader.lean", "rightAt 17", "rightAt 19"),
                ("audit/Assemble.lean", "1024", "4096"),
                ("audit/Resolve.lean", "info.value == law", "true"),
                ("library/binary/Certificates.lean", "matchesIndex expected (index w)", "true"),
                ("review/Affine.lean", "x.testBit i.val", "x.testBit (2 - i.val)"),
                ("review/Affine.lean", "Identified (columns 17)", "Identified (columns 18)"),
                ("proofs/Affine.lean", "bits 1, bits 7", "bits 1, bits 0"),
                ("audit/Kernel.lean", "Quot.sound", "Classical.choice"),
                ("language/Terms.lean", "Observation.certified", "Observation.observe"),
                ("language/Affine.lean", "model.target == expected", "true"),
                ("library/binary/Observation.lean", "x.branch ∈ branches", "True"),
                ("bin/entalith", "packet.compare(reports[0])", "reports[0]"),
                ("tools/review_session.py", "self._inventory != self._contents()", "False"),
                ("audit/Main.lean", "toJson request", "Json.null"),
                ("tools/goals.py", "text[::-1]", "text"),
                ("tools/evidence.py", "pack(self.item, fresh) != self.data", "False"),
            ]:
                with self.subTest(file=file):
                    source = original.sources[file]
                    self.assertTrue(old.encode() in source, f"missing mutation in {file}")
                    (root / file).write_bytes(source.replace(old.encode(), new.encode()))
                    with self.assertRaisesRegex(ReviewError, f"reviewed input changed: {file}"):
                        Review.load(root)
                    (root / file).write_bytes(source)

    def test_schema_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = (ROOT / "review/inputs.toml").read_text()
            self.assertIn("schema = 2", lock)
            (Path(tmp) / "review").mkdir()
            (Path(tmp) / "review/inputs.toml").write_text(lock.replace("schema = 2", "schema = 1"))
            with self.assertRaisesRegex(ReviewError, "unsupported review schema"):
                Review.load(Path(tmp))

    def test_unknown_challenge(self):
        with self.assertRaisesRegex(ValueError, "unknown challenge"):
            Review.load().request("other", example("covered"))

    def test_plan_input_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "untrusted.ent"
            path.write_bytes(b"x" * (PLAN_LIMIT + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                read_plan(path)
            path.write_bytes(b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                read_plan(path)

    def test_artifact_scope_and_bounds(self):
        with self.assertRaisesRegex(ValueError, "has no image"):
            Review.load().request("reader17", example("covered"), b"")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "untrusted.wasm"
            path.write_bytes(bytes(ARTIFACT_LIMIT + 1))
            with self.assertRaisesRegex(ValueError, "artifact exceeds"):
                bounded_read(path, "artifact", ARTIFACT_LIMIT)

    def test_cli_usage(self):
        result = subprocess.run([sys.executable, ROOT / "tools/replay.py"], capture_output=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn(b"usage:", result.stderr)

    def test_documented_plans(self):
        for doc, name in [("REPLAY", "covered"), ("LANGUAGE", "direct")]:
            page = (ROOT / "docs" / f"{doc}.md").read_text()
            self.assertIn(f"```text\n{example(name)}```", page)

    def test_upstream_explicit(self):
        with self.assertRaisesRegex(ValueError, "needs --qristal"):
            Review.load().upstream(None, "GraphFace")


class ReplayTests(unittest.TestCase):
    def protocol_cases(self, case, review):
        plan = example("protocol")
        case("protocol", "protocol", plan)
        case("three-jobs", "protocol", plan, 1, "expected Publication.ThreeJobs",
             override={"goal": "Publication.ThreeJobs"})
        case("progress", "protocol", plan, 1, "expected Publication.Progress",
             override={"goal": "Publication.Progress"})
        case("step-for-start", "protocol", plan.replace("start, step", "step, start"),
             1, "requires Publication.Start")
        case("no-closure", "protocol", "target protocol;\nderive start using initial;\n"
             "derive result using induct(start);\nconclude result;",
             2, "induct.closed requires Publication.Closure")
        case("no-permission", "protocol", plan.replace("derive output using safe;\n", "")
             .replace("step, output)", "step)"), 2, "induct.adequate requires Publication.Permission")
        case("no-payload", "protocol", plan.split("derive seen")[0] +
             "derive result using release(safeState, issued, current);\nconclude result;",
             2, "release.result requires Publication.Payload")
        case("no-left-report", "protocol", plan.split("derive issued")[0] +
             "derive current using reports(safeState);\nconclude current;",
             2, "reports.branchA requires Reader.Left")
        case("no-right-report", "protocol", plan.replace("derive b using right;\n", "")
             .replace("safeState, a, b", "safeState, a"), 2, "reports.branchB requires Reader.Right")
        case("no-report-coverage", "protocol", plan.replace("derive parts using split;\n", "")
             .replace("all, parts)", "all)"), 2, "payload.split requires Reader.Split")
        rules = list(review.challenges["protocol"]["rules"].items())
        case("old-branch-proof", "protocol", plan.replace("using right;", "using later;"),
             1, "requires Reader.Right, b proves Reader.RightLater",
             override={"rules": [*rules, ("later", "Reader.later")]})
        case("static-payload", "protocol", plan.replace(
            "payload(safeState, current, seen, lift, all, parts)", "join(seen, lift, all, parts, a, b)"),
             1, "requires Publication.Payload, answer proves Reader.GlobalBytes",
             override={"rules": [*rules, ("join", "Reader.join")]})

    def binding_cases(self, case, review):
        for name in ("unique", "ambiguous", "inconsistent"):
            case(name, name, example(name))
        plan = example("unique")
        case("missing-evidence", "unique", plan.replace("derive accepted using check;\n", "")
             .replace("certify(accepted)", "certify"), 2, "certify.accepted requires Affine.FactorOK")
        original = review.challenges["unique"]["bindings"]["certify"]
        args = original["arguments"]

        def change(label, code, reason, **kw):
            case(label, "unique", plan, code, reason,
                 override={"bindings": [("certify", {**original, **kw})]})

        change("wrong-type", 1, "w cannot bind", arguments=[*args[:-1], "Affine.movement"])
        change("wrong-input", 1, "accepted does not match",
               arguments=[*args[:-2], "Affine.split", args[-1]])
        change("wrong-law", 1, "accepted does not match", premises=["Affine.DirectionOK"])
        change("wrong-conclusion", 1, "conclusion does not match", result="Affine.Split")
        change("missing-law", 3, "missing declared law", premises=[])
        change("extra-law", 3, "premise count", premises=original["premises"] * 2)
        change("open-parameter", 3, "unresolved dependent parameter", arguments=args[:-1])
        change("wrong-level", 3, "level-zero specialization", universes=[1])
        case("unbound-type", "unique", plan, 3, "unresolved dependent parameter",
             override={"bindings": []})

    def product_cases(self, case, review):
        # Recover a candidate from the literal rows. Independently bind the measured
        # digest, then require the kernel to compare the file and the declaration.
        rows = re.findall(rb"^  0x([0-9a-f]+)", review.sources["review/ProductImage.lean"], re.M)
        marked = b"".join(bytes.fromhex(row.decode())[::-1] for row in rows)
        self.assertEqual(marked[-1], 1)
        data = marked[:-1]
        measured = json.loads((ROOT / "experiments/wasm/inspection.json").read_bytes())
        self.assertEqual(len(data), measured["product"]["bytes"])
        self.assertEqual(sha256(data).hexdigest(), measured["product"]["sha256"])
        self.assertEqual(sha256(data[135:]).hexdigest(), measured["gfMul"]["tableSha256"])
        plan = example("product")
        case("product", "product", plan)
        case("match", "product", plan, artifact=data)
        for label, altered in [
            ("code-edit", data[:63] + b"\x01" + data[64:]),
            ("moved-segment", data[:128] + b"\x81" + data[129:]),
            ("larger-memory", data[:32] + b"\x12" + data[33:]),
            ("data-edit", data[:135] + b"\x00" + data[136:]),
            ("trailing", data + b"\x00"),
            ("short", data[:-1]),
            ("empty-image", b""),
        ]:
            case(label, "product", plan, 1, "artifact differs from reviewed Product.image",
                 artifact=altered)
        missing = plan.replace("derive polynomial using field;\n", "").replace(", polynomial)", ")")
        edited = data[:135] + bytes([data[135] ^ 1]) + data[136:]
        for name, candidate, code, reason in [
            ("no-field", missing, 2, "contract.field requires Product.Arithmetic"),
            ("empty-plan", "", 2, "no derivation"),
            ("unfinished", plan.split("conclude")[0], 2, "missing conclusion"),
            ("malformed", "unrecognized;", 3, "expected target"),
        ]:
            case(name, "product", candidate, code, reason, artifact=data)
            case("bad-" + name, "product", candidate, 1, "artifact differs", artifact=edited)
        case("wrong-binding", "product", plan, 1, "artifact differs",
             override={"image": "Product.exp"}, artifact=data)

    def compare_individual(self, cases, batch):
        # A fresh process per plan. No added module, modified registry, prior
        # environment or build product may be necessary for a public example.
        targets = {name: req["review"]["target"] for name, req, *_ in cases}
        env = {**os.environ, "LEAN_PATH": "absent", "LEAN_SYSROOT": "absent",
               "LAKE_HOME": "absent", "ELAN_TOOLCHAIN": "absent"}
        tested = []
        with tempfile.TemporaryDirectory() as cwd:
            for path, optional in public_examples():
                name = path.stem
                with self.subTest(individual=name):
                    args = [sys.executable, ROOT / "tools/replay.py", targets[name], path, "--json"]
                    if optional:
                        args.extend(["--qristal", CHECKOUT.resolve()])
                    proc = subprocess.run(args, capture_output=True, cwd=cwd, env=env, timeout=480)
                    self.assertEqual(proc.returncode, batch[name]["code"], proc.stderr or proc.stdout[:500])
                    report = json.loads(proc.stdout)
                    self.assertEqual(report["plan_sha256"], sha256(path.read_bytes()).hexdigest())
                    self.assertEqual(report, batch[name])
                    tested.append(name)
            # Check real file reads and the text renderer as well as JSON.
            # These are additional runs of batch cases, not new public plans.
            requests = {name: request for name, request, *_ in cases}
            comparisons = [("match", False), ("data-edit", False), ("bad-empty-plan", True),
                           ("unfinished", True), ("no-field", True)]
            plan, image = Path(cwd) / "input.ent", Path(cwd) / "input.wasm"
            for name, as_json in comparisons:
                with self.subTest(artifact=name):
                    request = requests[name]
                    plan.write_text(request["plan"], encoding="ascii")
                    image.write_bytes(bytes(request["artifact"]))
                    args = [sys.executable, ROOT / "tools/replay.py", "product", plan, "--artifact", image]
                    if as_json:
                        args.append("--json")
                    proc = subprocess.run(args, capture_output=True, cwd=cwd, env=env, timeout=480)
                    self.assertEqual(proc.returncode, batch[name]["code"], proc.stderr or proc.stdout[:500])
                    if as_json:
                        self.assertEqual(json.loads(proc.stdout), batch[name])
                    else:
                        text = proc.stdout.decode()
                        self.assertEqual(text, render(batch[name]) + "\n")
                        marker = "matched Product.image  " + sha256(image.read_bytes()).hexdigest()
                        if name == "match":
                            self.assertIn(marker, text.splitlines())
                        else:
                            self.assertNotIn("matched ", text)
                            self.assertIn("artifact differs from reviewed Product.image", text)
        print(f"{len(tested)} individual CLI reports match the batch", ", ".join(tested))
        print(f"{len(comparisons)} additional file CLI controls matched")

    def check_walkthrough(self, paused):
        # Document the current diagnostic without pinning a changing review hash.
        lines = render(paused).splitlines()
        self.assertTrue(lines[-1].startswith("review  " + paused["review_sha256"]))
        full = render(paused).replace(paused["review_sha256"], "<sha256>")
        self.assertIn(f"```text\n{full}\n```", (ROOT / "docs/REPLAY.md").read_text())

    def registered_cases(self, review, upstream):
        # The test harness is a separate reviewer for the adversarial inputs.
        # Neither its new registrations nor their module are in the product lock.
        self.assertNotIn("tests/Adversarial.lean", review.sources)
        challenge = review.challenges["reader17"]
        control = dict(challenge, module="tests.Adversarial",
                       rules={**challenge["rules"], **{
                           k: "Adversarial." + k for k in
                           ("retainedLaw", "hidden", "choice", "clean", "renamed", "duplicate",
                            "viaOpaque", "throughOpaque", "viaPartial", "viaNative")}})
        cases = []

        def case(name, target, plan, code=0, reason="", *, override=None, artifact=None):
            request = review.request(target, plan, artifact)
            if override:
                request["review"].update(override)
            cases.append((name, request, code, reason))

        covered = example("covered")
        for name in ("covered", "hand", "direct", "repair"):
            case(name, "reader17", example(name))
        case("loose", "loose17", example("loose"))
        case("loose-without-answer", "loose17",
             "target loose17;\nderive gap using limit;\nconclude gap;",
             2, "limit.answer requires Reader.GlobalBytes")
        case("sensor", "sensor", example("sensor"))
        case("layout", "layout", example("layout"))
        self.product_cases(case, review)
        self.binding_cases(case, review)
        self.protocol_cases(case, review)
        case("bounded", "bounded", example("bounded"))
        case("bounded_direct", "bounded", example("bounded_direct"))
        for name in ("bounded", "bounded_direct"):
            case(name + "-total-success", "bounded", example(name), 1, "expected Bounded.NoError",
                 override={"goal": "Bounded.NoError"})
        case("missing-down", "bounded",
             example("bounded").replace("derive minus using down;\n", "").replace(", minus)", ")"),
             2, "join.decrease requires Bounded.Down")
        case("bounds-alone", "layout", example("layout").replace(
            "derive lookup using whenIntact;\n", "").replace("addresses, lookup", "addresses"),
            2, "combine.contents requires Layout.Preserves")
        case("conflict", "reader18", example("conflict"))
        case("paused", "reader17", example("paused"), 2, "join.branchB requires Reader.Right")
        case("empty", "reader17", "", 2, "no derivation")
        case("target-only", "reader17", "target reader17;", 2, "no derivation")
        case("no-root", "reader17", covered.split("conclude")[0], 2, "missing conclusion")
        case("wrong-root", "reader17", "target reader17;\nderive a using left;\nconclude a;",
             1, "expected Reader.GlobalBytes, received Reader.Left")
        case("same-byte-stale-epoch", "reader17", covered.replace("using right", "using later"),
             1, "requires Reader.Right, b proves Reader.RightLater")
        case("swapped", "reader17", covered.replace("a, b)", "b, a)"), 1, "requires Reader.Left")
        case("duplicate-premise", "reader17", covered.replace("a, b)", "a, a)").replace(
            "derive b using right;\n", ""), 1, "requires Reader.Right, a proves Reader.Left")
        case("reversed-inclusion", "reader17", example("repair").replace("using realize", "using cover"),
             1, "lift.link requires Reader.Realization")
        case("missing-coverage", "reader17", covered.replace("all, parts", "parts").replace(
            "derive all using cover;\n", ""), 1, "requires Reader.Coverage")
        case("wrong-exposure", "reader18", covered, 1, "expected target reader18")
        case("forged-success", "reader17", '{"status":"checked"}', 3, "expected target")
        case("unregistered", "reader17", covered.replace("using right", "using certified"),
             1, "unregistered rule certified")
        case("injection", "reader17", covered.replace("using right;", "using right; #eval 1"),
             3, "malformed rule arguments")
        case("cycle", "reader17", covered.replace("using left;", "using left(a);"),
             3, "needs earlier step a")
        case("duplicate-name", "reader17", covered.replace("derive b ", "derive a "),
             3, "duplicate step")
        case("extra-arg", "reader17", covered.replace("a, b)", "a, b, b)"), 3, "no premise for b")
        case("disconnected", "reader17", covered.replace("derive b", "derive c using left;\nderive b"),
             3, "unreachable step")
        case("extra-root", "reader17", covered + "conclude a;", 3, "trailing statement")
        case("tab-crlf", "reader17", covered.replace(" ", "\t").replace("\n", "\r\n"))
        case("long-line", "reader17", "--" + "x" * 511, 3, "line exceeds")
        case("step-limit", "reader17", "target reader17;\n" + "".join(
            f"derive x{i} using left;\n" for i in range(65)), 3, "exceeds 64 steps")
        case("over-size", "reader17", " " * (PLAN_LIMIT + 1), 3, "exceeds 16384")
        case("comments", "reader17", "-- untrusted text\n" + covered)

        adversary = {"moduleName": control["module"], "rules": list(control["rules"].items())}
        for rule, code, reason in [
            ("retainedLaw", 1, "is not a theorem"),
            ("hidden", 1, "Adversarial.retainedLaw"),
            ("choice", 1, "Classical.choice"),
            ("viaOpaque", 0, ""),
            ("throughOpaque", 1, "Adversarial.retainedLaw"),
            ("viaPartial", 1, "unsupported dependency Adversarial.partialValue"),
            ("viaNative", 1, "native_decide"),
            ("clean", 0, ""),
            ("renamed", 1, "requires Reader.Right, b proves Adversarial.AliasRight"),
        ]:
            case(rule, "reader17", covered.replace("using right", "using " + rule),
                 code, reason, override=adversary)
        for label, rule, arg, status, reason in [
            ("hidden-argument", "ignoreInput", "hiddenInput", 1, "Adversarial.retainedLaw"),
            ("clean-argument", "ignoreInput", "cleanInput", 0, ""),
            ("proof-argument", "useInput", "proofInput", 1, "proof cannot bind"),
            ("boxed-proof", "unbox", "cleanBox", 0, ""),
            ("boxed-axiom", "unbox", "hiddenBox", 1, "Adversarial.retainedLaw"),
        ]:
            bound = {"universes": [], "arguments": ["Adversarial." + arg], "premises": [], "result": "Reader.Right"}
            case(label, "reader17", covered.replace("using right", "using apply"), status, reason,
                 override={**adversary, "rules": [*adversary["rules"], ("apply", "Adversarial." + rule)],
                           "bindings": [("apply", bound)]})
        levels = ["derive x0 using right;"]
        levels.extend(f"derive x{i} using duplicate(x{i-1}, x{i-1});" for i in range(1, 11))
        case("expansion-limit", "reader17", "\n".join(["target reader17;", *levels, "conclude x10;"]),
             3, "expanded proof exceeds", override=adversary)

        if upstream:
            case("graph", "graph", example("graph"))
            case("net", "net", example("net"))
            case("unchecked-balance", "net", "target net;\nderive circulation using certify;\n"
                 "conclude circulation;", 2, "certify.accepted requires Graph.NetOK")
            case("changed-graph", "graph", example("graph"), 1,
                 "expected Graph.ChangedMinimum, received Graph.Minimum",
                 override={"goal": "Graph.ChangedMinimum"})
            case("upstream", "qristal17", example("upstream"))
        return cases

    def test_registered_plans(self):
        review = Review.load()
        cases = self.registered_cases(review, CHECKOUT is not None)
        with tempfile.TemporaryDirectory(prefix="entalith test ") as tmp:
            fixtures = ["tests/Adversarial.lean", "tests/Product.lean", "tests/Invocation.lean",
                        "tests/Binary.lean", "tests/Protocol.lean"]
            test_sources = {path: (ROOT / path).read_bytes() for path in fixtures}
            test_review = replace(review, sources={**review.sources, **test_sources})
            ws = Workspace(test_review, Path(tmp), CHECKOUT)
            ws.stage("tests.Product")
            ws.stage("tests.Invocation")
            ws.stage("proofs.Initializer")
            ws.stage("proofs.Observation")
            for fixture, oracle in [("Protocol", protocol_oracle), ("Binary", affine_oracle)]:
                ws.stage("tests." + fixture, main=True)
                output = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                               "--run", f"tests/{fixture}.lean"], ws.work, ws.env)
                oracle.check(output.decode())
            requests = [req for _, req, _, _ in cases]
            reports = ws.replay(requests)
            approvals = [req["review"] for req in requests]
            modules = sorted({"proofs.Initializer", "proofs.Observation", "tests.Invocation"} |
                             {a["moduleName"] for a in approvals})
            names = {name for approval in approvals for _, name in approval["rules"]}
            # The partial dependency must stop traversal before axiom collection.
            # Boundary.lean checks the wrapper and both underlying declarations.
            names.remove("Adversarial.viaPartial")
            names.update(approval["goal"] for approval in approvals)
            for approval in approvals:
                for _, binding in approval["bindings"]:
                    names.update(binding["arguments"])
                    names.update(binding["premises"])
                    names.add(binding["result"])
            names.update({"Reader.noUniqueAt18", "Layout.withoutIntegrity",
                          "Entalith.Octets.encode_injective", "Entalith.Octets.readPrefix",
                          "Entalith.Octets.readAfter", "Entalith.Octets.sized_encode",
                          "Entalith.Octets.sameOffset", "Entalith.Wasm.installed",
                          "Product.extendsCall", "Product.wrongLayout",
                          "Bounded.boundaryErrors", "Reference.original", "Reference.sameClaim",
                          "Reference.usingOriginal", "Reference.twoViews",
                          "Reference.rawNotFixed", "Reference.publicParity",
                          "Reference.mixed", "Reference.lateSample", "Reference.noneFeasible",
                          "Entalith.Observation.refuted", "Entalith.Observation.noAnswer",
                          "Entalith.Observation.Branch.observed_output",
                          "Entalith.Observation.certifiedView",
                          "Publication.exactSet", "Publication.noProgress", "Publication.pendingThird",
                          "Product.Initializer.writes", "Product.Initializer.covers",
                          "Product.Initializer.boundary", "Product.Initializer.missingHighBit",
                          "Product.wrongPolynomial", "Product.changedTable", "Product.badPrestate",
                          "Entalith.Projection.forced_unique_iff",
                          "Entalith.Projection.forced_conflict_iff",
                          "Entalith.Projection.forced_empty_iff"})
            names.update({"Entalith.Wasm.decoder_correspondence", "Entalith.Wasm.checked_iff",
                          "Entalith.Wasm.progress", "Entalith.Wasm.terminates",
                          "Entalith.Wasm.evaluation_iff", "Entalith.Wasm.Executes.unique",
                          "Entalith.Wasm.Interface.Return.forces", "InvocationControls.product",
                          "InvocationControls.accumulate", "InvocationControls.allowed",
                          "InvocationControls.counterexample", "Entalith.Wasm.Trace.recheck_iff",
                          "Entalith.Wasm.Trace.Checkpoint.saved", "Entalith.Wasm.Trace.joined_iff",
                          "InvocationControls.Branch.joined", "InvocationControls.Branch.overwritten",
                          "InvocationControls.Branch.mismatch",
                          "Entalith.Wasm.Trace.extend_preserves", "Entalith.Wasm.Trace.extend_zero"})
            if CHECKOUT is not None:
                names.update({"Graph.refuteChanged", "Graph.unbalanced"})
            shutil.copyfile(ROOT / "tests/Kernel.lean", Path(tmp) / "Boundary.lean")
            result = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true",
                           "--run", "Boundary.lean", *modules, "--roots", *sorted(names)],
                          ws.work, ws.env).decode()
            self.assertIn(f"axiom cross-check: {len(names)} declarations", result)
            replay_counts = re.findall(r"^control replay: (\d+) roots, (\d+) declarations$", result, re.M)
            self.assertEqual(len(replay_counts), 1, result)
            roots, reachable = map(int, replay_counts[0])
            named = len(names)
            self.assertIn("declaration type mismatch", result)
            self.assertIn("hole rejected", result)
            self.assertIn("changed proof, changed proposition and missing dependency rejected", result)
            self.assertIn("theorem replaced by an axiom rejected by policy", result)
            print(result.strip())
        by_name = {name: report for (name, *_), report in zip(cases, reports, strict=True)}
        self.check_walkthrough(by_name["paused"])
        if INDIVIDUAL:
            self.compare_individual(cases, by_name)
        if REPORT:
            # A combined test environment has extra, intentionally bad rules.
            # Do not attach the production review identity to those reports.
            for report in reports:
                report["test_base_review_sha256"] = report.pop("review_sha256")
            REPORT.write_text(json.dumps(by_name, sort_keys=True, indent=2) + "\n")
        for (name, _, code, reason), report in zip(cases, reports, strict=True):
            with self.subTest(name=name):
                self.assertEqual(report["code"], code, report.get("reason"))
                self.assertIn(reason, report.get("reason", ""))
                if not code:
                    expected = {"graph": ["propext", "Quot.sound"], "layout": ["propext"]}
                    if report["target"] == "bounded":
                        expected[name] = ["propext"]
                    if report["target"] in {"product", "unique", "ambiguous", "inconsistent", "net", "protocol"}:
                        expected[name] = ["propext", "Quot.sound"]
                    self.assertEqual(report["axioms"], expected.get(name, []))
                    self.assertIn(report["goal"], report["statement"])
                    self.assertLessEqual(set(report["statement"]), set(report["dependencies"]))
        for name in ("unique", "ambiguous", "inconsistent"):
            row = by_name[name]
            self.assertEqual(row["imports"], [{"rule": "Entalith.certify", "binding": {
                **review.challenges[name]["bindings"]["certify"], "universes": []}}])
            self.assertIn("Entalith.Binary.Identified", row["statement"])
            self.assertIn("Entalith.Binary.indexed", row["dependencies"])
            self.assertNotIn("Entalith.certify", row["statement"])
            self.assertNotIn("Affine.combination", row["statement"])
            self.assertLessEqual(set(row["imports"][0]["binding"]["arguments"]),
                                 set(row["dependencies"]))
        self.assertEqual(by_name["hidden-argument"]["path"],
                         ["Adversarial.hiddenInput", "Adversarial.retainedLaw"])
        self.assertIn("Adversarial.cleanInput", by_name["clean-argument"]["dependencies"])
        self.assertEqual(by_name["boxed-axiom"]["path"],
                         ["Adversarial.hiddenBox", "Adversarial.retainedLaw"])
        self.assertIn("Adversarial.cleanBox", by_name["boxed-proof"]["dependencies"])
        self.assertIn("Reader.right", by_name["boxed-proof"]["dependencies"])
        self.assertEqual(by_name["bounded"]["statement"], by_name["bounded_direct"]["statement"])
        self.assertNotIn("Bounded.direct", by_name["bounded"]["dependencies"])
        self.assertNotIn("Bounded.join", by_name["bounded_direct"]["dependencies"])
        protocol = by_name["protocol"]
        self.assertEqual(protocol["imports"][0]["binding"]["universes"], [0])
        for dep in ["Entalith.Protocol.sound", "Entalith.Core.Holds.discharge",
                    "Publication.certificate", "Reader.left", "Reader.right", "Reader.partition",
                    "Publication.reports", "Publication.payload"]:
            self.assertIn(dep, protocol["dependencies"])
            self.assertNotIn(dep, protocol["statement"])
        self.assertNotIn("Reader.GlobalBytes", protocol["dependencies"])
        for dep in ["Publication.agreed", "Publication.CoveredBy", "Publication.Genuine",
                    "Publication.Published", "Reader.pending", "Reader.lower"]:
            self.assertIn(dep, protocol["statement"])
        self.assertNotIn("Product.Initializer.writes", by_name["product"]["dependencies"])
        self.assertNotIn("matched_image", by_name["product"])
        self.assertEqual(by_name["match"]["matched_image"], "Product.image")
        self.assertEqual(by_name["match"]["artifact_bytes"], 903)
        self.assertNotIn("matched_image", by_name["data-edit"])
        for key in ("no-field", "empty-plan", "unfinished", "malformed"):
            self.assertEqual(by_name[key]["matched_image"], "Product.image")
            denied = by_name["bad-" + key]
            self.assertNotIn("matched_image", denied)
            self.assertNotIn("checked", denied)
            self.assertNotIn("used", denied)
        self.assertNotIn("Product.Contract", by_name["no-field"]["checked"])
        for dep in ["Product.image", "Product.decode", "Entalith.Wasm.invoke",
                    "Entalith.Wasm.decodeModule", "Entalith.Wasm.instantiate",
                    "Entalith.Wasm.readU32", "Entalith.Wasm.readI32", "Product.LayoutOK",
                    "Entalith.Polynomial.remainder"]:
            self.assertIn(dep, by_name["product"]["statement"])
        for dep in ["Entalith.Polynomial.product_correct", "Entalith.LogTable.sound",
                    "Product.certified", "Layout.preserves"]:
            self.assertIn(dep, by_name["product"]["dependencies"])
            self.assertNotIn(dep, by_name["product"]["statement"])
        self.assertIn("Entalith.Projection.forced_unique_iff", by_name["loose"]["dependencies"])
        self.assertIn("Reader.witness", by_name["repair"]["dependencies"])
        self.assertIn("Reader.exclude", by_name["repair"]["dependencies"])
        self.assertNotIn("Reader.right", by_name["repair"]["dependencies"])
        for name in ("hand", "direct", "repair", "comments", "tab-crlf"):
            self.assertEqual(by_name[name]["statement"], by_name["covered"]["statement"])
        self.assertNotIn("Adversarial.retainedLaw", by_name["clean"]["dependencies"])
        self.assertIn("Adversarial.aliasLaw", by_name["hidden"]["dependencies"])
        self.assertIn("Entalith.Projection.covered", by_name["sensor"]["dependencies"])
        self.assertIn("Entalith.Core.entailment_sound", by_name["covered"]["dependencies"])
        self.assertIn("Entalith.Core.scope_preservation", by_name["covered"]["dependencies"])
        self.assertIn("Entalith.Projection.covered", by_name["covered"]["dependencies"])
        self.assertNotIn("Reader.byHand", by_name["covered"]["dependencies"])
        self.assertEqual(by_name["paused"]["line"], 8)
        self.assertEqual(by_name["paused"]["checked"][-1], "Reader.Left")
        self.assertNotIn("Reader.join", by_name["paused"]["dependencies"])
        self.assertNotIn("Reader.GlobalBytes", by_name["paused"]["checked"])
        self.assertNotIn("checked", by_name["hidden"])
        self.assertEqual(by_name["hidden"]["path"], [
            "Adversarial.hidden", "Adversarial.aliasLaw", "Adversarial.retainedLaw"])
        self.assertEqual(by_name["choice"]["path"][-1], "Classical.choice")
        self.assertIn("Adversarial.opaqueFact", by_name["viaOpaque"]["dependencies"])
        self.assertEqual(by_name["throughOpaque"]["path"], [
            "Adversarial.throughOpaque", "Adversarial.opaqueLaw", "Adversarial.retainedLaw"])
        self.assertIn("native_decide", by_name["viaNative"]["path"][-1])
        self.assertNotIn("checked", by_name["viaPartial"])
        self.assertFalse(any(n.startswith(("Qristal.", "Reader.", "Graph."))
                             for n in by_name["sensor"]["dependencies"]))
        self.assertEqual(by_name["covered"]["checked"][-1], "Reader.GlobalBytes")
        if CHECKOUT is not None:
            graph = by_name["graph"]["dependencies"]
            self.assertEqual(by_name["net"]["statement"], by_name["graph"]["statement"])
            for dep in ("Entalith.certify", "Entalith.Flow.circulation",
                        "Entalith.Flow.zero_net_balanced", "Qristal.GraphFace.optimal"):
                self.assertIn(dep, by_name["net"]["dependencies"])
            for dep in ("Qristal.GraphFace.optimal", "Qristal.GraphFace.exact_gap",
                        "Entalith.Flow.zero_net_balanced", "Entalith.Core.bridge_sound"):
                self.assertIn(dep, graph)
            self.assertIn("Qristal.Recovery.geometry_cover_payload", by_name["upstream"]["dependencies"])
            self.assertEqual(by_name["upstream"]["statement"], by_name["covered"]["statement"])
        print(f"{len(reports)} replay cases", sorted(Counter(r["code"] for r in reports).items()))
        lines = (ROOT / "docs/VALIDATION.md").read_text().splitlines()
        for row in validation_rows(by_name, named, roots, reachable):
            print(row)
            key = row.split("|")[1].strip()
            with self.subTest(measurement=key):
                self.assertEqual([s for s in lines if s.startswith(f"| {key} |")], [row])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qristal", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--individual", action="store_true",
                        help="also run each example through the public CLI in a separate process")
    args = parser.parse_args()
    CHECKOUT, REPORT, INDIVIDUAL = args.qristal, args.report, args.individual
    unittest.main(argv=[sys.argv[0]], verbosity=2)
