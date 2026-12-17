"""Independent local reviews of changed declarations. Never edit the issuing lock."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import HERE, canonical, cases, change
from matrix import (Inputs, forecast, recorded, Project, Review, ROOT, Selection, Submission, build, changed, codes, digest,
                    issue, packet, publish, refused, require)
import evidence
from goals import Goal

REGISTRY = "review/profiles.toml"
SHARED = "library/binary/Observation.lean"
OTHER = "language/Sampling.lean"


def variants(sources):
    old = sources[SHARED].decode()
    same = "w.epoch == s.epoch"
    yield "unselected", {OTHER: change(sources[OTHER].decode(), "def maxWorlds : Nat := 16",
                                        "def maxWorlds : Nat := 15").encode()}
    catalogue = "review/challenges.toml"
    yield "addition", {
        REGISTRY: sources[REGISTRY] + b"""
[spare]
schema = "study.nibble/1"
library = "proofs.Spare"
goal = "Spare.Fits"
verifier = "language.SpareMain"
""",
        "language/SpareMain.lean": (HERE / "SpareMain.lean").read_bytes(),
        "proofs/Spare.lean": (HERE / "Spare.lean").read_bytes(),
        catalogue: sources[catalogue] + b"""
[spare]
module = "proofs.Spare"
goal = "Spare.Four"
scope = "The number four fits in a nibble."
[spare.rules]
small = "Spare.nibble"
""",
    }
    # Additional controls distinguish the statement, the proof constructor
    # and a build-only change unrelated to the selected computation.
    for label, file, note in (("editor", "tools/frontend.py", b"\n# editor-only change\n"),
                              ("inference", "language/Infer.lean", b"\n-- inference-only change\n")):
        yield label, {file: sources[file] + note}
    # The readable goals, theorem names and dependency inventories are
    # unchanged. Shift each branch in both the subject and its witness
    # after decoding. This intentionally bad translation still type-checks.
    file = "language/Terms.lean"
    shifted = change(sources[file].decode(), "mkRawNatLit s.branch", "mkRawNatLit (s.branch + 1)")
    yield "translated", {file: change(shifted, "mkRawNatLit w.branch", "mkRawNatLit (w.branch + 1)").encode()}
    # Equivalent project driver, new approved identity. Must invalidate
    # the automatic proposals even though every statement is the same.
    yield "selected", {
        REGISTRY: change(sources[REGISTRY].decode(), "language.ProjectMain", "language.OtherMain").encode(),
        "language/OtherMain.lean": sources["language/ProjectMain.lean"],
    }
    yield "reversed", {SHARED: change(old, same, "s.epoch == w.epoch").encode()}
    yield "changed", {SHARED: change(old, same, "w.epoch == s.branch").encode()}
    # No change to the type of certified. Its new proof uses a theorem
    # behind which there is a dependency the policy has never authorized.
    ax = change(old, "theorem certified (s", """axiom hidden : ∀ {P : Prop}, P → P

theorem indirect {P : Prop} (p : P) : P := hidden p

theorem certified (s""")
    ax = change(ax, "Raw s value :=\n  certify", "Raw s value :=\n  indirect <| certify")
    yield "axiom", {SHARED: ax.encode()}
    kernel = "audit/Kernel.lean"
    yield "strict", {kernel: change(sources[kernel].decode(), " && n != `Quot.sound", "").encode()}
    yield "absent", {SHARED: None}
    yield "skew", {}


@contextmanager
def alternative(base, edits):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        text = (base.root / "review/inputs.toml").read_text()
        for name, body in (base.sources | edits).items():
            if body is not None:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
            if name in edits:
                previous = f'"{name}" = "{digest(base.sources[name])}"\n' if name in base.sources else ""
                new = f'"{name}" = "{digest(body)}"\n' if body is not None else ""
                text = change(text, previous, new) if previous else text + new
        if not edits:
            text = change(text, base.lock["lean_commit"], "0" * 40)
        (root / "review/inputs.toml").write_text(text)
        yield Review.load(root)


def exercise(current):
    # Exercise the new independent driver and a registered .ent route to
    # the same proof. Neither is in the original distribution's registry.
    args = [dict(number=4), dict(number=16)]
    with build(current) as ws:
        rows = ws.run_profile("spare", "study.nibble/1", args)
        require([r["input"] for r in rows] == args, "spare input")
        codes = [r["report"]["code"] for r in rows]
        require(codes == [0, 1] and "Spare.nibble" in rows[0]["report"]["dependencies"]
                and "expected fits 16" in rows[1]["report"]["reason"], rows)
    with build(current) as ws:
        goal = Goal.select(current, "spare")
        text = """module Number;
import reviewed spare;
contract word = Spare.Four;
claim fits using small;
conclude fits;
"""
        reports = evidence.run(ws, [evidence.Submission(goal, source) for source in
                                    (text, change(text, "using small", "using unknown"))])
        require(reports[0]["approved"] and not reports[1]["approved"], reports)
        return dict(driver=codes, registered=[r["code"] for r in reports])


def refuse_translation(ws, filename, interfaces):
    """The writer and reader agree. Test the independent inverse at each interface."""
    ws.compile({"experiments.projects.Ground": (HERE / "Ground.lean").read_bytes()}, main=None)
    script = ws.work / filename
    script.write_bytes((HERE / script.name).read_bytes())
    run = subprocess.run([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", script.name],
                         cwd=ws.work, env=ws.env, capture_output=True, timeout=180)
    output = (run.stdout + run.stderr).decode()
    require(run.returncode == 1 and output.count("error:") == len(interfaces) and
            output.count("is not definitionally equal to target") == len(interfaces), output[:1500])
    for key in interfaces:
        require(key in output, key)
    return len(interfaces)


def compare(label, current, item, previous, initial):
    inputs = Inputs(current, item.selected, item.project, previous)
    plan = asyncio.run(forecast(inputs, None))
    print("Before replay", label, canonical(plan).decode(), flush=True)
    prior = Submission(item.selected, item.project, previous)
    refused(packet.for_audit, "different review", previous, current, item.selected, None)
    if label == "absent":
        refused(packet.dependencies, "unreviewed module", current, item.selected)
        require(plan["unknown"] == list(item.project.order), plan)
        return dict(refused="missing dependency", unknown=plan["unknown"])
    if label == "skew":
        def construct():
            with build(current):
                raise AssertionError("skewed compiler")
        refused(construct, "unexpected Lean revision")
        require(plan["unknown"] == list(item.project.order), plan)
        return dict(refused="different compiler", unknown=plan["unknown"])
    with build(current) as ws:
        report, work, data = issue(ws, prior)
        fresh, _, independent = issue(ws, item, share=False)
        require(canonical(report) == canonical(fresh) and data == independent, label)
        require(report["review_sha256"] != initial["review_sha256"], label)
        unaffected = label in ("unselected", "addition", "editor")
        require((report["environment"] == initial["environment"]) == unaffected, label)
        require(work["recipes"] == (["Board.reading", "Pulse.tick"] if unaffected else []), work)
        require(changed(work) == ("" if unaffected else "BASP"), work)
        # Re-label an otherwise stale proposal with today's inventory.
        # Deliberately force the recipes through the new environment. Even
        # exact old witnesses cannot carry an approval across this boundary.
        supplied = packet.envelope(previous)
        supplied["report"]["environment"] = report["environment"]
        altered = Submission(item.selected, item.project, canonical(supplied))
        retry, forced, reissued = issue(ws, altered)
        require(forced["recipes"] == ["Board.reading", "Pulse.tick"], forced)
        require(canonical(retry) == canonical(fresh) and reissued == independent, label)
        first = report["modules"][0]["report"]
        expected = initial["modules"][0]["report"]
        interfaces = ("Terms.goal", "Terms.raw", "Terms.projection")
        failures = refuse_translation(ws, "Readback.lean", interfaces) if label == "translated" else 0
        if label == "selected":
            require(report["environment"]["driver"] == "language.OtherMain", label)
        if unaffected or label in ("reversed", "selected", "inference", "translated"):
            statement = label in ("reversed", "translated")
            reason = "same" if unaffected else ("statement" if statement else "derivation")
            for before, after in zip(initial["modules"], report["modules"], strict=True):
                require(before["target"] == after["target"], label)
                require(before["report"]["goal"] == after["report"]["goal"], label)
                require((before["type_sha256"] != after["type_sha256"]) == (label == "translated"), label)
                require((before["statement_sha256"] != after["statement_sha256"]) == statement, label)
                if label == "translated":
                    a, b = (m["report"]["derivation"] for m in (before, after))
                    require(all(x["type_sha256"] != y["type_sha256"] for x, y in zip(a, b, strict=True)),
                            "missed changed proof type")
            require(list(work["changes"].values()) == [reason] * 4, work)
            require(data and data != previous and codes(report) == "0000", label)
            require(first["dependencies"] == expected["dependencies"] and
                    first["statement"] == expected["statement"] and first["axioms"] == expected["axioms"], label)
            require(packet.for_audit(data, current, item.selected, item.project) == item.project, label)
        elif label == "changed":
            require(not data and codes(report) == "1111" and "fails the witness" in report["reason"], report.get("reason"))
        elif label in ("axiom", "strict"):
            require(not data and codes(report) == "1111" and "unapproved axioms" in report["reason"], label)
            path = first["path"]
            if label == "axiom":
                require(path == ["Entalith.Observation." + n for n in ("certified", "indirect", "hidden")], path)
            else:
                require(path[-1] == "Quot.sound", path)
        else:
            raise AssertionError(label)
    return dict(codes=codes(report), changed=changed(work), classifications=work["changes"],
                impact=recorded(inputs, plan, fresh),
                translation_proofs_refused=failures, recipes=work["recipes"],
                reason=report.get("reason"), path=first.get("path"),
                forced_proposals=forced["recipes"], forced_codes=codes(retry),
                same_dependencies=first["dependencies"] == expected["dependencies"],
                same_root_types=(all(old["type_sha256"] == new["type_sha256"]
                                     for old, new in zip(initial["modules"], report["modules"], strict=True))
                                 if data else None))


def codebook_drift(review):
    """One field can be wrong in every generated term without affecting any byte calculation."""
    selected = Selection.read(ROOT / "goals/literals/roots.json")
    item = Submission(selected, Project.read(ROOT / "contracts/literals/project.json", selected))
    with build(review) as ws:
        original, _, data = issue(ws, item)
        require(data is not None, "expected a complete table proof")
    file = "language/CodebookTerms.lean"
    edit = change(review.sources[file].decode(), "mkRawNatLit t.epoch", "mkRawNatLit (t.epoch + 1)")
    with alternative(review, {file: edit.encode()}) as other, build(other) as ws:
        refused(packet.for_audit, "different review", data, other, selected, None)
        altered, _, modified = issue(ws, item)
        require(modified and modified != data, "shifted terms must type check under a different review")
        for a, b in zip(original["modules"], altered["modules"], strict=True):
            require(a["type_sha256"] != b["type_sha256"], a["name"])
            for key in ("goal", "statement", "dependencies", "axioms"):
                require(a["report"][key] == b["report"][key], (a["name"], key))
        failures = refuse_translation(ws, "TableReadback.lean", ("Book.premise", "Book.goal"))
    return dict(modules=len(original["modules"]), old_packet_refused=True,
                translation_proofs_refused=failures)


def matrix():
    base = next(cases())
    item = Submission(base.selected, base.project)
    with build() as ws:
        initial, _, previous = issue(ws, item)
        review = ws.review
    results = {}
    for label, edits in variants(review.sources):
        with alternative(review, edits) as current:
            results[label] = compare(label, current, item, previous, initial)
            if label == "addition":
                results[label]["controls"] = exercise(current)
            print(label, results[label])
    return dict(review=review.identity, old_packets_refused=len(results), changes=results,
                codebook_drift=codebook_drift(review))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    publish(HERE / "reviews.json", matrix(), parser.parse_args().record)
