"""Replay the edit model and compare concrete Python and Lean results."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from repair.surface import Edit, apply
from replay import call


def cases():
    operations = [("", "a"), ("a", ""), ("a", "b"), ("b", "aa"), ("ab", "b"), ("aa", "")]
    edits = [Edit(gap, old, new) for gap in range(4) for old, new in operations]
    for text in ["", "#", "a", "b", "a#a", "#ab", "aab", "aa#ab#ba"]:
        for first in edits:
            yield text, (first,)
            for second in edits:
                offset = first.start + len(first.old) + second.start
                if offset > first.start:
                    yield text, (first, Edit(offset, second.old, second.new))


def execute(driver, proposals=None):
    with tempfile.TemporaryDirectory(prefix="repair-model-") as tmp:
        env = dict(os.environ, LEAN_PATH=tmp)
        dest = Path(tmp) / "experiments/repair/Repair.olean"
        dest.parent.mkdir(parents=True)
        lean = ["lean", "-DautoImplicit=false", "-DwarningAsError=true"]
        call([*lean, "-o", dest, "experiments/repair/Repair.lean"], ROOT, env)
        call(["leanchecker", "--verbose", "--fresh", "experiments.repair.Repair"],
             ROOT, env, timeout=480)
        args = []
        if proposals is not None:
            sample = Path(tmp) / "edits.json"
            sample.write_text(json.dumps(proposals))
            args.append(sample)
        return call([*lean, "--run", f"experiments/repair/{driver}.lean", *args], ROOT, env)


def compare_proposals(cases):
    examples = [dict(before=before, after=p.text,
                     edits=[vars(e) for e in sorted(p.draft.edits, key=lambda e: e.start)])
                for before, p in cases]
    result = execute("Examples", examples).decode().strip()
    if result != f"Lean matched {len(examples)} concrete proposals and rejected both context changes":
        raise AssertionError(result)
    print(result)


def main():
    output = execute("Compare")
    lines = iter(output.decode().splitlines())
    for name in ("preserves", "stale", "retired", "original"):
        axioms = ("depends on axioms: [propext, Quot.sound]" if name in ("preserves", "original")
                  else "does not depend on any axioms")
        if next(lines) != f"'Entalith.Repair.{name}' {axioms}":
            raise AssertionError(f"unreviewed assumptions for {name}")
    passed = total = 0
    for (text, script), line in zip(cases(), lines, strict=True):
        total += 1
        try:
            ours = "+" + apply(text, script)
            passed += 1
        except ValueError:
            ours = "-"
        if ours != line:
            raise AssertionError((text, script, ours, line))
    print(f"Repair model agrees on {total} scripts, {passed} changed and {total - passed} refused")


if __name__ == "__main__":
    main()
