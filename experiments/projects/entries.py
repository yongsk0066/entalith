"""Measure actual observation entry points, including their local module sets."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import HERE, ROOT, canonical, cases, change
from matrix import Review, Submission, build, publish, require, run
from goals import OBSERVATION
from projects import _request
from replay import call, dependencies, module_file
from reviews import alternative, variants
import evidence
sys.path[:0] = [str(ROOT / k) for k in ("tests", "experiments/wasm")]
from contract_cases import cases as corpus, image_bytes
from images import neighbor

AGGREGATE = "language.Main"
FLAGS = ["-DautoImplicit=false", "-DwarningAsError=true"]


def arguments(driver, items, review):
    profile = review.profiles.select("observation", OBSERVATION)
    if driver == profile.project:
        return [_request(item, {}, True, True) for item in items]
    if driver == profile.verifier:
        return [dict(plan=i.source, raw=i.goal.raw.decode("ascii"), typesOnly=i.check) for i in items]
    return [item.request(review) for item in items]


def local(names):
    # The installed Lean/Std toolchain is shared by all three executables.
    return {s for s in names if s.split(".")[0] not in {"Init", "Lean", "Std"}}


def census(ws, driver, requests, original):
    # Use the exact imports of the staged file, then inspect the two
    # environments in the running program. This copy never issues evidence.
    src = (ws.work / module_file(driver)).read_text()
    line, = [s for s in src.splitlines() if s.startswith("  let env ← importModules")]
    body = change(src, line, line + """
  IO.println (toJson (env.header.moduleNames.map Name.toString)).compress""")
    probe = ws.work / "Census.lean"
    probe.write_text(body + """
run_meta do
  IO.println (toJson ((← getEnv).header.moduleNames.map Name.toString)).compress
""")
    path = ws.work / "census.json"
    path.write_bytes(canonical(requests))
    rows = call([ws.lean, *FLAGS, "--run", probe.name, path], ws.work, ws.env)
    imports, library, *replies = map(json.loads, rows.splitlines())
    require(canonical(original) == canonical(replies), "instrumentation changed results")
    return local(imports), local(library)


def link(ws, driver, requests, original):
    inputs = sorted(ws.work.rglob("*.c"))
    require(set(inputs) == {ws.work / module_file(m).with_suffix(".c") for m in ws.built}, driver)
    prefix = Path(ws.lean).parents[1]
    exe = ws.work / "linked"
    call([prefix / "bin/leanc", "-O0", "-leanshared", "-Xlinker", "-rpath", "-Xlinker",
          prefix / "lib/lean", "-o", exe, *inputs, "-lleanshared"], ws.work, ws.env)
    # Check the defined initializers in the linked executable, not only
    # the filenames passed to the linker. macOS adds a leading underscore.
    raw = subprocess.check_output(["nm", exe], text=True)
    symbols = {t[-1].lstrip("_") for row in raw.splitlines() if len(t := row.split()) >= 3 and t[-2].upper() == "T"}
    candidates = {k[:-5].replace("/", ".") for k in ws.review.sources if k.endswith(".lean")}
    linked = {m for m in candidates if "initialize_" + m.replace(".", "_") in symbols}
    require(linked == ws.built, ("missing linked initializers", sorted(ws.built - linked)))
    path = ws.work / "native.json"
    path.write_bytes(canonical(requests))
    rows = [json.loads(s) for s in call([exe, path], ws.work, ws.env).splitlines()]
    require(canonical(original) == canonical(rows), "linked reports")
    return linked


def rebuild(ws, driver, items, original):
    # Experimental upper bound on reuse across reviews. Restore only from
    # the original private build, after comparing the whole source closure.
    # The production session itself ends on any lock change.
    edits = dict(variants(ws.review.sources))
    rows = {}
    for label in ("unselected", "addition", "reversed"):
        with alternative(ws.review, edits[label]) as other, build(other) as fresh:
            current = other.resolve(driver)
            affected = {m for m, body in current.items() if ws.review.resolve(m)[m] != body}
            while True:
                old = set(affected)
                affected |= {m for m, body in current.items() if old.intersection(dependencies(body))}
                if affected == old:
                    break
            for m in current.keys() - affected - {driver}:
                product = module_file(m).with_suffix(".olean")
                dest = fresh.work / product
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((ws.work / product).read_bytes())
                fresh.built.add(m)
            before = set(fresh.built)
            requests = arguments(driver, items, other)
            actual = fresh.run_driver(driver, requests)
            require(canonical(actual) == canonical(original), label)
            compiled = {str(path.relative_to(fresh.work)) for path in fresh.work.rglob("*.lean")}
            require(compiled == {str(module_file(m)) for m in affected | {driver}}, (label, compiled))
            rows[label] = sorted(fresh.built - before - {driver})
    require(not rows["addition"] and rows["reversed"] and
            bool(rows["unselected"]) == (driver == AGGREGATE), (driver, rows))
    return rows


def observe(driver, items):
    with build() as ws:
        profile = ws.review.profiles.select("observation", OBSERVATION)
        ws.stage(driver, emit_c=True)
        requests = arguments(driver, items, ws.review)
        original = ws.invoke(driver, requests, ws.work)
        imports, library = census(ws, driver, requests, original)
        require(imports | {driver} == ws.built, ("staged vs loaded", sorted(imports ^ ws.built)))
        require(library == set(ws.review.resolve(profile.library)), ("different semantic imports", library))
        linked = link(ws, driver, requests, original)
        if driver == profile.project:
            reports = [r for r, _ in run(ws, items)]
        else:
            reports = evidence.run(ws, items, aggregate=driver == AGGREGATE)
        rebuilt = rebuild(ws, driver, items, original)
        print(driver, len(ws.built), len(imports), len(library), len(linked), {k: len(v) for k, v in rebuilt.items()})
        return dict(staged=sorted(ws.built), loaded=sorted(imports), semantic=sorted(library),
                    linked=sorted(linked), rebuilt=rebuilt, requests=len(items)), reports


def check():
    review = Review.load()
    profile = review.profiles.select("observation", OBSERVATION)
    tests = corpus(review, False, image_bytes(review), neighbor())
    chosen = [c for c in tests if c.submission.goal.description["format"] == profile.schema]
    require(len(chosen) == 63, "missing observation cases")
    inputs = [c.submission for c in chosen]
    # All three drivers reconstruct their own environments from source.
    entries = {}
    entries[profile.verifier], standalone = observe(profile.verifier, inputs)
    entries[AGGREGATE], mixed = observe(AGGREGATE, inputs)
    verdicts = Counter()
    for c, left, right in zip(chosen, standalone, mixed, strict=True):
        require(canonical(left) == canonical(right) and left["code"] == c.code, c.name)
        verdicts[left["status"]] += 1
        if left["approved"]:
            require(evidence.pack(c.submission, left) == evidence.pack(c.submission, right), c.name)
    board = [c for c in cases() if c.label in {"original", "stale", "projection", "replace", "chain-break"}]
    entries[profile.project], results = observe(profile.project, [Submission(c.selected, c.project) for c in board])
    for c, result in zip(board, results, strict=True):
        require("".join(str(m["report"]["code"]) for m in result["modules"]) == c.codes, c.label)
    for driver in (profile.verifier, profile.project):
        require(not any("Sampling" in m or "Wasm" in m or "Invocation" in m
                        for m in entries[driver]["staged"]), "profile leak")
    return dict(review=review.identity, entries=entries, compared=dict(verdicts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    publish(HERE / "entries.json", check(), parser.parse_args().record)
