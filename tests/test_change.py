"""Compare predictions and actual kernel judgments, including adverse transfers."""
from __future__ import annotations

from collections import Counter
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)]
from evidence import Packet, Submission, pack, run
from experiments.handoff.rebuild import STRATEGIES, construct
from goals import Goal, canonical, decode
from observation_oracle import outcomes, pairs, project, tiny, unsolved, worlds
from repair import obstruction, transport
from repair.correspondence import correspondence, coverage, obligation
from repair.transport import Incompatible, prescribe
from replay import Review, ReviewError, Workspace, call, installation

APP = ROOT / "experiments/application"


def question(domain, step):
    return Goal.from_file((APP / domain / step / "goal.json").read_bytes())


def earlier(domain):
    return (APP / f"submissions/{domain}-ent-base/proof.ent").read_text("ascii")


def submit(selected, proof, **updates):
    return Submission(selected, canonical({**proof, **updates}).decode("ascii"))


def matched():
    for _, goal, *_ in tiny(observed=True):
        yield goal
    for goal, *_ in pairs():
        yield goal


def branch(n, eq, rhs, read, key=0):
    return dict(inputs=n, equations=eq, rhs=rhs, project=[read], offset="0",
                observe=["1"], bias="0", id=key)


def single(b):
    return Goal(dict(format="entalith.observation/1", answer="1", epoch=3, branches=[b]))


class Change(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = Review.load()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.ws = Workspace(cls.review, Path(tmp.name), installed=installation(None, cls.review))

    def check(self, items, expected):
        results = []
        for offset in range(0, len(items), 32):
            results.extend(run(self.ws, items[offset:offset+32]))
        self.assertEqual(len(results), len(expected))
        for item, report, code in zip(items, results, expected, strict=True):
            self.assertEqual(report["code"], code, (item.source, report.get("reason")))
            self.assertEqual(report["approved"], code == 0 and not item.check)
            self.assertEqual(report["goal_sha256"], item.goal.identity)
            if report["approved"]:
                self.assertEqual(report["target"], "change")
                self.assertEqual(report["axioms"], ["propext", "Quot.sound"])
                self.assertEqual(report["model"]["target"], item.goal.expected)
                self.assertEqual(report["derivation"][-1]["rule"], item.goal.description["kind"])
            else:
                with self.assertRaises(ValueError):
                    pack(item, report)
        return results

    def test_handoff_closure(self):
        ws = self.ws
        ws.stage("audit.Kernel")
        ws.stage("library.binary.Decision")
        names = ["maintenance.Range", "handoff.Deletion", "handoff.Factor",
                 "handoff.History", "handoff.Packed"]
        ws.compile({f"experiments.{key}":
                    (ROOT / "experiments" / (key.replace(".", "/") + ".lean")).read_bytes()
                    for key in names}, main=None)
        data = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                     ROOT / "tests/Handoff.lean"], ws.work, ws.env)
        self.assertIn(b"27 handoff theorems", data)
        print(data.decode().strip())

    def test_strict_closure(self):
        ws = self.ws
        ws.stage("audit.Kernel")
        ws.stage("library.binary.Decision")
        # The converse and diagnostic theorems are outside all runtime profiles.
        ws.compile({f"experiments.maintenance.{name}":
                    (ROOT / f"experiments/maintenance/{name}.lean").read_bytes()
                    for name in ("Range", "Dependency", "Premises")}, main=None)
        data = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                     ROOT / "tests/Change.lean"], ws.work, ws.env)
        self.assertIn(b"27 change theorems", data)
        print(data.decode().strip())

    def test_standalone_factors(self):
        # Each strategy sees only the old factor, the models and the public answer.
        # Fill the same source skeleton and audit without the old proof or map.
        issued = []
        for domain in ("join", "registry"):
            before, current, loss = (question(domain, case) for case in ("base", "one", "two"))
            previous, now, missing = [g.description["branches"][0] for g in (before, current, loss)]
            answer = before.description["answer"]
            old = earlier(domain)
            prior = re.search(r"witness ([01]+);", old)[1], re.findall(r"mix ([01]+);", old)
            template = (APP / f"submissions/{domain}-ent-one/proof.ent").read_text("ascii")
            for strategy in STRATEGIES:
                candidate = construct(previous, now, answer, prior, strategy)
                self.assertIsNone(candidate.fallback)
                body = "\n".join([f"witness {candidate.word};", *(f"  mix {row};" for row in candidate.mix)])
                updated, count = re.subn(r"witness [01]+;(?:\s+mix [01]+;)+", body, template)
                self.assertEqual(count, 1)
                issued.append(Submission(current, updated))
                with self.assertRaisesRegex(ValueError, "Feasible input"):
                    construct(previous, missing, answer, prior, strategy)
        issued_reports = run(self.ws, issued)
        replay = []
        for item, report in zip(issued, issued_reports, strict=True):
            self.assertTrue(report["approved"], report.get("reason"))
            packet = pack(item, report)
            domain = "join" if "JoinSuffix" in item.source else "registry"
            goal = question(domain, "one")
            selected = goal.assess("preserve", question(domain, "base"))
            with self.assertRaises(ReviewError):
                Packet.read(self.review, selected, packet)
            replay.append(Packet.read(self.review, goal, packet))
        fresh = run(self.ws, [p.item for p in replay])
        for packet, result in zip(replay, fresh, strict=True):
            self.assertEqual(packet.compare(result)["status"], "AUDITED")
        self.assertEqual(len(replay), 12)

    def test_rebuild_boundaries(self):
        # The old unrestricted reader is constant. A new reader has the
        # same value at every feasible point, but a larger unrestricted image.
        old = branch(2, ["10", "01"], "00", "00")
        changed = branch(2, ["10", "01"], "00", "10")
        old_factor = ("00", ["00"])
        self.assertEqual(construct(old, changed, "0", old_factor, "affine").fallback, "range gap")
        with self.assertRaisesRegex(ValueError, "previous evidence"):
            construct(old, changed, "0", ("00", ["10"]), "residual")
        # The first old equation remains, the second flips its right
        # side and moves. A new offset preserves the answer.
        origin = branch(2, ["10", "01"], "00", "11")
        new = dict(origin, equations=["10", "00", "01"], rhs="001", bias="1")
        candidate = construct(origin, new, "0", ("00", ["11"]), "residual")
        self.assertEqual((candidate.word, candidate.mix, candidate.route), ("01", ["101"], ("residual",)))
        self.assertEqual(candidate.used, ((0,),))
        # Whole combination survives, individual old rows no longer do.
        new = branch(2, ["11", "00"], "00", "11")
        candidate = construct(origin, new, "0", ("00", ["11"]), "recheck")
        self.assertEqual((candidate.route, candidate.used), (("recheck",), ((0, 1),)))
        # No reuse of a current word or row under an unrelated branch.
        moved = dict(new, id=7)
        for method in ("restore", "affine"):
            self.assertEqual(construct(origin, moved, "0", ("00", ["11"]), method).fallback,
                             "different coordinates")

    def test_prescribe_multiple(self):
        empty = branch(2, ["00"], "0", "00")
        identity = (["10", "01"], ["1"], "00")
        samples = [("00", "01"), ("10", "10"), ("01", "01")]
        d, c, z = prescribe(empty, empty, identity, "00", samples)
        self.assertEqual(c, identity[1])
        for x, y in samples:
            self.assertEqual(project(d, z, x), y)
        for extra in (("00", "11"), ("11", "01")):
            prescribe(empty, empty, identity, "00", [extra])
            with self.assertRaisesRegex(Incompatible, "affine relation"):
                prescribe(empty, empty, identity, "00", [*samples, extra])
        restricted = dict(empty, equations=["10"])
        with self.assertRaisesRegex(ValueError, "outside current feasible"):
            prescribe(restricted, restricted, identity, "00", [("10", "00")])
        with self.assertRaisesRegex(Incompatible, "individual point"):
            prescribe(restricted, restricted, identity, "00", [("00", "10")])
        with self.assertRaisesRegex(ValueError, "current witness"):
            prescribe(restricted, restricted, identity, "10", [])
        for malformed in ((["10"], ["1"], "00"), (identity[0], ["x"], "00"),
                          (identity[0], ["1"], "000")):
            with self.assertRaisesRegex(ValueError, "substitution shape"):
                prescribe(empty, empty, malformed, "00", [])

    def test_domain_oracle(self):
        # Commit to each expected verdict from enumeration before consulting
        # the advisory producer. Only the fixed Lean driver runs the evidence.
        forecasts = []
        for g in matched():
            values = set(outcomes(g))
            kind = ("empty" if not values else "conflict" if len(values) > 1 else
                    "different" if values != {g["answer"]} else "positive")
            forecasts.append((Goal(g), kind))
        items = []
        for goal, kind in forecasts:
            proof = obstruction.propose(goal)
            if kind == "positive":
                self.assertIsNone(proof)
            else:
                self.assertEqual(proof["kind"], kind)
                items.append(submit(goal.assess(kind), proof))
        print("Independent finite decisions", dict(Counter(k for _, k in forecasts)))
        self.assertEqual(len(items), 188)
        self.check(items, [0] * len(items))

    def test_scope_and_wrong_inputs(self):
        first = branch(1, ["1"], "1", "1")
        second = branch(2, ["11"], "0", "11", 6)
        goal = Goal(dict(single(first).description, branches=[first, second]))
        proof = obstruction.propose(goal)
        x, y = proof["samples"]
        self.assertNotEqual(x["branch"], y["branch"])
        selected = goal.assess("conflict")
        items = [submit(selected, proof)]
        for samples in ([x, x], [dict(x, input="0"), y], [x, dict(y, reading=x["reading"])],
                        [x, dict(y, input="10")]):
            items.append(submit(selected, proof, samples=samples))
        for samples in ([x], [x, dict(y, input="0")], [x, dict(y, branch=55)],
                        [x, dict(y, extra=1)], [x, dict(y, input=0)]):
            items.append(submit(selected, proof, samples=samples))
        items.extend([submit(selected, proof, unchecked=True),
                      submit(selected, proof, format="another/1")])
        for sample in (x, y):
            items.append(submit(goal.assess("different"), proof, kind="different", samples=[sample]))
        empty = single(branch(1, ["1", "1"], "10", "1"))
        proof = obstruction.propose(empty)
        for rows in (proof["contradictions"], [dict(branch=0, mix="10")], [], [dict(branch=1, mix="11")]):
            items.append(submit(empty.assess("empty"), proof, contradictions=rows))
        self.check(items, [0] + [1]*4 + [3]*7 + [1, 0] + [0, 1, 3, 3])

    def test_constrained_transport(self):
        # For the two feasible bytes every function to the earlier two
        # bytes is affine on this set. Issue all four, including collapses.
        before, after = (question("registry", step) for step in ("base", "one"))
        xs = [x for x, _, _ in worlds(after.description["branches"][0])]
        ys = [y for y, _, _ in worlds(before.description["branches"][0])]
        self.assertEqual((xs, ys), (["01000010", "01001010"], ["01000010", "01010010"]))
        items, derived, invalid = [], [], []

        def record(before, after, proof, points):
            items.append(submit(after.assess("preserve", before), proof))
            normal = obligation(after, proof, points)
            self.assertEqual(set(outcomes(normal.goal.description)), {normal.goal.description["answer"]})
            derived.append(normal)
            x, y = points[-1]
            changed = y[:-1] + ("0" if y[-1] == "1" else "1")
            bad = obligation(after, proof, [*points[:-1], (x, changed)])
            self.assertNotEqual(set(outcomes(bad.goal.description)), {bad.goal.description["answer"]})
            invalid.append(bad)

        for images in product(ys, repeat=2):
            points = list(zip(xs, images, strict=True))
            proof = transport.propose(earlier("registry"), before, after, points=points)
            for x, y in points:
                self.assertEqual(project(proof["columns"], proof["shift"], x), y)
            checks, info = correspondence(before, after, proof, points)
            self.assertTrue(info["spans_current"] and all(r["matches"] for r in checks))
            self.assertEqual(info["selected_dimension"], 1)
            record(before, after, proof, points)

        # Begin at the captured word. The other points constrain a chosen
        # mathematical extension. They were never observed in the caller.
        before, after = (question("join", step) for step in ("base", "one"))
        now = after.description["branches"][0]
        words = [x for x, _, _ in worlds(now)]
        basis = [format(3729, "012b")[::-1]]
        for dimension in range(5):
            info = coverage(now, basis)
            self.assertEqual(info["selected_dimension"], dimension)
            self.assertEqual(info["current_dimension"], 4)
            if dimension < 4:
                self.assertIn(info["outside_span"], words)
                basis.append(info["outside_span"])
        self.assertTrue(info["spans_current"])
        for images in (basis, [basis[0]] * 5):
            points = list(zip(basis, images, strict=True))
            proof = transport.propose(earlier("join"), before, after, points=points)
            for x in words:
                image = project(proof["columns"], proof["shift"], x)
                self.assertEqual(image, x if images == basis else basis[0])
            record(before, after, proof, points)
        x = format(int(basis[0], 2) ^ int(basis[1], 2) ^ int(basis[2], 2), "012b")
        fourth = (x, basis[1])
        transport.propose(earlier("join"), before, after, points=[fourth])
        with self.assertRaisesRegex(ValueError, "affine relation.*0, 1, 2, 3"):
            transport.propose(earlier("join"), before, after, points=[*points[:3], fourth])

        for batch, reports in ((items, self.check(items, [0] * 6)), (derived, run(self.ws, derived))):
            received = []
            for item, report in zip(batch, reports, strict=True):
                self.assertEqual(report["code"], 0, report.get("reason"))
                data = pack(item, report)
                received.append(Packet.read(self.review, item.goal, data, source=item.source))
            checked = run(self.ws, [receipt.item for receipt in received])
            for receipt, report in zip(received, checked, strict=True):
                self.assertEqual(receipt.compare(report)["status"], "AUDITED")
        for report in run(self.ws, invalid):
            self.assertEqual(report["code"], 1, report.get("reason"))
            self.assertFalse(report["approved"])

    def test_transport(self):
        items, predicted = [], []
        for domain in ("join", "registry"):
            prior, current, loss = [question(domain, step) for step in ("base", "one", "two")]
            source = earlier(domain)
            change = current.assess("preserve", prior)
            prior_word = next(line.split()[1][:-1] for line in source.splitlines() if "witness " in line)
            data = transport.propose(source, prior, current, prior_word=prior_word)
            self.assertEqual(data, decode((ROOT / f"contracts/changes/{domain}-map.json").read_bytes()))
            self.assertEqual(prior_word == data["witness"], domain == "join")
            # On the actual inputs, independently evaluate the map for
            # every permitted current word. It need not be injective.
            old = {x: v for x, _, v in worlds(prior.description["branches"][0])}
            for word, _, result in worlds(current.description["branches"][0]):
                mapped = project(data["columns"], data["shift"], word)
                self.assertEqual(old[mapped], result)
            broken = source.replace("witness " + prior_word, "witness " + "0" * len(prior_word))
            base = submit(change, data)
            items.extend([base, submit(change, data, previous_source=broken),
                          submit(change, data, witness="0"*len(prior_word))])
            predicted.extend([0, 1, 1])
            for key in ("columns", "equations"):
                rows = data[key]
                items.extend([submit(change, data, **{key: ["0"*len(rows[0])] * len(rows)}),
                              submit(change, data, **{key: rows[1:]})])
                predicted.extend([1, 3])
            # Match the new digest but keep stale mathematics.
            altered = current.description
            b = altered["branches"][0]
            b["bias"] = str(1 - int(b["bias"][0])) + b["bias"][1:]
            switched = Goal(altered)
            items.append(submit(switched.assess("preserve", prior), data, goal_sha256=switched.identity))
            predicted.append(1)
            with self.assertRaises(ValueError):
                transport.propose(source, prior, loss)
            negative = obstruction.propose(loss)
            items.append(submit(loss.assess("conflict"), negative))
            predicted.append(0)
        results = self.check(items, predicted)
        for offset in (0, 9):
            report = results[offset]
            self.assertGreater(len(report["checked"]), 1)
            self.assertIn("Entalith.Observation.Recode.apply", report["dependencies"])
            self.assertEqual(results[offset+1]["checked"], [])
            self.assertEqual(results[offset+2]["checked"], report["checked"][:-1])

    def test_witness_image(self):
        prior, current = (question("registry", step) for step in ("base", "one"))
        selected = current.assess("preserve", prior)
        proof = decode((ROOT / "contracts/changes/registry-map.json").read_bytes())
        self.assertEqual(proof["witness"], "01000010")
        shifts = [proof["shift"], "00010000", "00001000"]
        inputs = [project(proof["columns"], z, proof["witness"]) for z in shifts]
        self.assertEqual(inputs, ["01000010", "01010010", "01001010"])
        self.assertEqual({x for x, _, _ in worlds(prior.description["branches"][0])}, set(inputs[:2]))
        items = [submit(selected, proof, shift=z) for z in shifts]
        reports = self.check(items, [0, 0, 1])
        for item, other, report in zip(items[:2], [items[1], items[0]], reports[:2], strict=True):
            packet = pack(item, report)
            with self.assertRaisesRegex(ReviewError, "bundle differs from the supplied source"):
                Packet.read(self.review, selected, packet, source=other.source)
            received = Packet.read(self.review, selected, packet, source=item.source)
            fresh, = self.check([received.item], [0])
            self.assertEqual(received.compare(fresh)["status"], "AUDITED")

    def test_exhaustive_substitutions(self):
        # Independently enumerate D, C and all inputs. The equation residual
        # A (D x + z) + b must agree with C (A' x + b'), even off the solution set.
        def functions(b, word):
            residual = project(b["equations"], b["rhs"], word)
            raw = project(b["project"], b["offset"], word)
            return residual, project(b["observe"], b["bias"], raw)

        def fits(a, b, d, c, z):
            for x in "01":
                residual, value = functions(b, x)
                expected = project([c], "0", residual), value
                if functions(a, project([d], z, x)) != expected:
                    return False
            return True

        family = [g["branches"][0] for k, g, *_ in tiny(observed=True) if k.endswith("0")]
        linear, affine, preserved = Counter(), Counter(), Counter()
        for a, b in product(family, repeat=2):
            valid = {v for v in product("01", repeat=3) if fits(a, b, *v)}
            unshifted = {v for v in valid if v[-1] == "0"}
            linear[len(unshifted)] += 1
            affine[len(valid)] += 1
            earlier_readings = {v for _, _, v in worlds(a)}
            if len(earlier_readings) == 1 and earlier_readings == {v for _, _, v in worlds(b)}:
                # Test the independently proved range criterion on all inputs.
                unrestricted = [{functions(s, x)[1] for x in "01"} for s in (a, b)]
                self.assertEqual(bool(valid), unrestricted[1] <= unrestricted[0])
                preserved["linear" if unshifted else "needs shift" if valid else "neither"] += 1
            if valid:
                (d,), (c,), z = transport.solve_map(a, b)
                self.assertIn((d, c, z), unshifted or valid)
            else:
                with self.assertRaisesRegex(ValueError, "no affine substitution"):
                    transport.solve_map(a, b)
        self.assertEqual(linear, {0: 3008, 1: 528, 2: 488, 4: 72})
        self.assertEqual(affine, {0: 2568, 1: 480, 2: 688, 4: 288, 8: 72})
        self.assertEqual(preserved, {"linear": 592, "needs shift": 232, "neither": 144})
        print("One-bit pairs by number of maps", dict(linear), dict(affine), dict(preserved))

    def test_full_dimensions(self):
        def unit(i, n):
            return "0"*i + "1" + "0"*(n-1-i)

        rows = [unit(i, 16) for i in range(16)]
        coefficients = [s + s for s in rows]
        answer, zero = "0100111001101001", "0"*16
        before = dict(id=8, inputs=32, equations=coefficients, rhs=answer, project=coefficients,
                      offset=zero, observe=rows, bias=zero)
        after = dict(before, equations=coefficients[::-1], rhs=answer[::-1])
        old = Goal(dict(format="entalith.observation/1", epoch=10, answer=answer, branches=[before]))
        now = Goal(dict(old.description, epoch=11, branches=[after]))
        proof = [f"certificate stable for alt0 at 10 observes {answer} {{", f"witness {answer}{zero};",
                 *(f"mix {s};" for s in rows), "}"]
        source = unsolved(old.description).replace("compose result", "\n".join([*proof, "compose result"]))
        data = transport.propose(source, old, now)
        self.assertEqual(data["columns"], [unit(i, 32) for i in range(32)])
        self.assertEqual(data["equations"], rows[::-1])
        self.assertEqual(data["shift"], "0"*32)
        selected = now.assess("preserve", old)
        self.check([submit(selected, data), submit(selected, data, equations=rows)], [0, 1])
        # Toggle the right side and observed offset together. The earlier
        # word is no longer a solution and a nonzero translation is required.
        shifted = dict(after, rhs=zero, offset=answer)
        changed = Goal(dict(now.description, epoch=12, branches=[shifted]))
        data = transport.propose(source, old, changed, prior_word=answer+zero)
        self.assertEqual(data["witness"], zero+zero)
        self.assertNotEqual(data["shift"], zero+zero)
        selected = changed.assess("preserve", old)
        self.check([submit(selected, data), submit(selected, data, shift=zero+zero)], [0, 1])

    def test_representation(self):
        old = single(branch(1, ["1"], "1", "1"))
        source = unsolved(old.description).replace("compose result",
            "certificate stable for alt0 at 3 observes 1 {\n  witness 1;\n  mix 1;\n}\ncompose result")
        now = single(branch(2, ["11"], "1", "11", 7))
        selected = now.assess("preserve", old)
        proof = transport.propose(source, old, now)
        self.assertEqual(proof["columns"], ["11"])
        self.check([submit(selected, proof), submit(selected, proof, columns=["10"])], [0, 1])
        # A linear map must send zero to zero. Here only a translation works.
        other = single(dict(branch(1, ["1"], "0", "1"), bias="1"))
        self.assertEqual(outcomes(other.description), ["1"])
        moved = transport.propose(source, old, other)
        self.assertEqual(moved["shift"], "1")
        chosen = other.assess("preserve", old)
        self.check([submit(chosen, moved), submit(chosen, moved, shift="0"),
                    submit(chosen, moved, shift="10"), submit(chosen, moved, shift=1)],
                   [0, 1, 3, 3])
        # A changed output on infeasible inputs can preclude even an affine
        # substitution. The constant predecessor cannot vary off the domain.
        constant = single(dict(branch(1, ["0"], "0", "0"), bias="1"))
        self.assertEqual(set(outcomes(constant.description)), {"1"})
        with self.assertRaises(transport.RangeGap) as caught:
            transport.solve_map(constant.description["branches"][0], other.description["branches"][0])
        gap = caught.exception
        self.assertEqual((gap.word, gap.value, gap.mix, gap.parity), ("1", "0", "1", 1))
        # The absence of a map does not block direct proof of either reading.
        items = []
        for goal, mix in [(constant, 0), (other, 1)]:
            cert = ("certificate stable for alt0 at 3 observes 1 {\n"
                    f"  witness 0;\n  mix {mix};\n}}\n")
            text = unsolved(goal.description).replace("compose result", cert + "compose result")
            items.append(Submission(goal, text))
        self.assertEqual([r["approved"] for r in run(self.ws, items)], [True, True])

    def test_independent_selection_and_packets(self):
        prior, current, loss = [question("registry", step) for step in ("base", "one", "two")]
        preserve = current.assess("preserve", prior)
        conflict = loss.assess("conflict")
        for q, wrong, data in [
                (preserve, current.assess("preserve", current), transport.propose(earlier("registry"), prior, current)),
                (conflict, loss.assess("different"), obstruction.propose(loss))]:
            item = submit(q, data)
            with self.assertRaises(ValueError):
                Goal.from_file(canonical(q.description))
            with self.assertRaises(ReviewError):
                Submission(wrong, item.source).request(self.review)
            with self.assertRaises(ReviewError):
                submit(q, data, goal_sha256="0"*64).request(self.review)
            with self.assertRaises(ValueError):
                Submission(q, item.source, b"").request(self.review)
            report, typed = self.check([item, Submission(q, item.source, check=True)], [0, 0])
            self.assertEqual(typed["status"], "TYPED")
            packet = pack(item, report)
            for unauthorized in (wrong, current, loss):
                with self.assertRaises(ReviewError):
                    Packet.read(self.review, unauthorized, packet)
            doc = decode(packet)
            doc["report"]["approved"] = 1
            changed = Packet.read(self.review, q, canonical(doc)+b"\n")
            with self.assertRaises(ReviewError):
                changed.compare(report)
            role = "map" if q == preserve else "conflict"
            formatted = (ROOT / f"contracts/changes/registry-{role}.json").read_text()
            self.assertEqual(decode(formatted.encode()), data)
            with self.assertRaisesRegex(ReviewError, "bundle differs from the supplied source"):
                Packet.read(self.review, q, packet, source=formatted)
            received = Packet.read(self.review, q, packet, source=item.source)
            fresh, = self.check([received.item], [0])
            self.assertEqual(received.compare(fresh)["status"], "AUDITED")
            with patch.object(self.ws, "run_profile", return_value=[{"input": {}}]):
                with self.assertRaises(ReviewError):
                    run(self.ws, [item])

    def test_cli_and_session(self):
        paths = APP / "join"
        goal = paths / "two/goal.json"
        selected = question("join", "two")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "pair.json"
            source.write_bytes(canonical(obstruction.propose(selected)))
            bundle = source.with_suffix(".vproof")
            command = [sys.executable, "-ISB", ROOT / "bin/entalith"]
            request = {"source": str(source), "expect": str(goal), "claim": "conflict", "bundle": str(bundle)}
            previous = str(paths / "base/goal.json")
            transfer = {"source": str(ROOT / "contracts/changes/join-map.json"),
                        "expect": str(paths / "one/goal.json"), "claim": "preserve"}
            valid = dict(transfer, previous_expect=previous)
            conflict = {k: v for k, v in request.items() if k != "bundle"}
            # Neither direction of a format mix-up may choose a claim,
            # issue a packet or carry the earlier selection to a later request.
            wrong = Path(tmp) / "wrong.vproof"
            text = str(ROOT / "contracts/changes/join-loss.ent")
            commands = (request, transfer, dict(conflict, previous_expect=previous),
                        dict(valid, mode="check"), valid, transfer,
                        dict(source=str(source), expect=str(goal), bundle=str(wrong)),
                        dict(request, source=text, bundle=str(wrong)), conflict)
            result = subprocess.run([*command, "session", "--json"],
                                    input=b"".join(canonical(q) + b"\n" for q in commands),
                                    cwd=tmp, capture_output=True, timeout=300)
            self.assertEqual(result.returncode, 3, result.stderr)
            replies = [decode(line) for line in result.stdout.splitlines()]
            self.assertEqual([r["sequence"] for r in replies], list(range(1, len(commands) + 1)))
            self.assertFalse(any(r["closed"] for r in replies))
            reports = [r["report"] for r in replies]
            self.assertEqual([r["code"] for r in reports], [0, 3, 3, 0, 0, 3, 3, 3, 0])
            self.assertEqual([r["approved"] for r in reports],
                             [True, False, False, False, True, False, False, False, True])
            self.assertFalse(wrong.exists())
            self.assertEqual([r["status"] for r in reports[6:8]], ["INVALID", "INVALID"])
            self.assertEqual(reports[3]["status"], "TYPED")
            self.assertEqual(reports[0]["goal_sha256"], reports[-1]["goal_sha256"])
            self.assertNotEqual(reports[0]["goal_sha256"], reports[4]["goal_sha256"])
            for args, code in [([], 1), (["--claim", "different"], 1), (["--claim", "preserve"], 3),
                               (["--claim", "conflict"], 0)]:
                result = subprocess.run([*command, "audit", bundle, "--source", source, "--expect", goal,
                                         "--json", *args], cwd=tmp, capture_output=True, timeout=300)
                self.assertEqual(result.returncode, code, result.stderr)
                if code == 0:
                    self.assertEqual(decode(result.stdout)["status"], "AUDITED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
