"""After the pilot, challenge the shared conflict diagnosis from two different base proofs."""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT / "experiments/editor")]
import changes
from design import TASKS, read, verify
from evidence import Submission, pack, run
from goals import Goal, canonical
from meter import require
from observation_oracle import project, unsolved, worlds
import pilot
from replay import Review, digest
from reproduce import audit, workspace


def separate(base, current, carry):
    """Use string parity and all feasible pairs, independently of the producer."""
    require(all(base[k] == current[k] for k in ("id", "inputs", "project", "observe", "offset", "bias")),
            "expected the same reader and input coordinates")
    mixes, rows = carry["original"], base["equations"]
    bits = "0" * len(rows)
    points = {w: out for w, _, out in worlds(current)}
    previous = carry["previous_word"]
    fits = project(current["equations"], "0" * len(current["rhs"]), previous)
    failed = next((i for i, (x, y) in enumerate(zip(fits, current["rhs"], strict=True)) if x != y), None)
    require(carry["failed_equation"] == failed and
            carry["retained_word"] == (previous if previous in points else None), "witness")
    values = {w: project(rows, bits, w) for w in points}
    losses = {}
    for x, y in combinations(points, 2):
        delta = {j for j, (a, b) in enumerate(zip(values[x], values[y], strict=True)) if a != b}
        trace = []
        for i, (a, b, mix) in enumerate(zip(points[x], points[y], mixes, strict=True)):
            used = [j for j, z in enumerate(mix) if z == "1" and j in delta]
            require(len(used) % 2 == (a != b), "wrong parity")
            if a != b:
                trace.append(dict(bit=i, previous_rows=used))
        # A split left side cannot be in the span of rows constant on this pair.
        if trace:
            losses[frozenset((x, y))] = trace
    return points, losses


def compare(label, step, arm, report, oracle):
    old, = read(f"{label}/base/goal.json")["branches"]
    new, = read(f"{label}/{step}/goal.json")["branches"]
    item, = report["impact"]["branches"]
    require(not report["approved"] and item["domain"] == oracle["relation"]
            and item["changed"][0]["field"] == "equation"
            and item["changed"][0]["row"] == oracle["first_equation"], "first change")
    carry = item["carry"]
    # All eight submitted base texts use one literal observation certificate.
    source = pilot.source(label, arm, "base", "unique").read_bytes()
    require(digest(source) == report["impact"]["previous_source_sha256"]
            and re.findall(r"\bwitness ([01]+);", source.decode("ascii")) == [carry["previous_word"]]
            and re.findall(r"\bmix ([01]+);", source.decode("ascii")) == carry["original"],
            "preview did not trace the submitted digits")
    points, losses = separate(old, new, carry)
    trace = item.get("lost_premises", [])
    if oracle["decision"] == "conflict":
        objection = report["obstruction"]
        require(objection["kind"] == "conflict" and not report["proposals"], "expected loss")
        samples = objection["samples"]
        selected = frozenset(s["input"] for s in samples)
        require(all(s["branch"] == new["id"] and points[s["input"]] == s["reading"] for s in samples)
                and losses[selected] == trace and trace, "wrong explanation")
        pair = json.loads(pilot.source(label, arm, step, "conflict").read_bytes())
        submitted = frozenset(p["bits"] for p in pair.values())
        require(losses[submitted] == trace and (arm != "GE" or selected == submitted), "trial pair")
    else:
        require(not losses and not trace and not report["obstruction"] and len(report["proposals"]) == 1,
                "reported a loss on a repair")
    old_word = int(carry["previous_word"][::-1], 2)
    failed = carry["failed_equation"]
    status = "fits" if failed is None else f"fails row {failed}"
    kept = sum(row is not None for row in carry["transformed"])
    explanation = ", ".join(f"{d['bit']} → {j}" for d in trace for j in d["previous_rows"])
    return pilot.cell(label, step, arm, oracle["first_equation"], f"{old_word} {status}",
                      f"{kept}/{len(carry['original'])}", len(losses), explanation or "—")


def inspect(path, goal, previous, question, prepared, editor, conflict):
    args = [ROOT / "bin/entalith-repair", path, "--generate", "--expect", goal,
            "--previous", previous, "--previous-expect", question, "--prepared", prepared, "--json"]
    resp = subprocess.run(args, capture_output=True, timeout=90)
    require(resp.returncode == (2 if conflict else 0), resp.stdout)
    report = json.loads(resp.stdout)
    if editor:
        editor.call("open", name=path.stem)
        editor.call("symbols")
        selection = dict(expect=str(goal), previous=str(previous), previousExpect=str(question), generate=True)
        offer = changes.preview(editor, selection)["result"]
        for key in ("impact", "notes", "proposals", "goal_sha256", "obstruction", "approved"):
            require(offer["report"][key] == report[key], f"CLI and editor disagree on {key}")
        if editor.kind == "vscode" and path.stem == "case0":
            changes.check_installation(editor)
    target = Goal.from_file(goal.read_bytes())
    require(target.identity == report["goal_sha256"] and not report["approved"], "wrong question")
    if conflict:
        item = Submission(target.assess("conflict"), canonical(report["obstruction"]).decode("ascii"))
    else:
        choice, = report["proposals"]
        if editor:
            require("result" in changes.apply(editor, offer), "could not apply")
            editor.call("save")
        else:
            path = path.with_suffix(".solved.ent")
            subprocess.run([*args, "--choose", choice["id"], "--out", path], check=True,
                           capture_output=True, timeout=90)
        require(digest(path.read_bytes()) == choice["proposed_sha256"], "wrong selected bytes")
        item = Submission(target, path.read_text("ascii"))
    return report, item


def collect(prepared, folder, editor):
    outputs = [pilot.cell("Task", "Edit", "Base", "First", "Prior input", "Mapped", "Pairs", "Bit → prior row"),
               pilot.cell("---", "---", "---", "---:", "---", "---:", "---:", "---")]
    examples = {False: [], True: []}
    controls = read("oracle.json")
    for label in sorted(TASKS):
        for step in ("x", "y"):
            task = HERE / label
            oracle = controls[label][step]
            loss = oracle["decision"] == "conflict"
            for arm in ("GE", "EX"):
                n = len(outputs) - 2
                prior, path = folder / f"prior{n}.ent", folder / f"case{n}.ent"
                shutil.copyfile(pilot.source(label, arm, "base", "unique"), prior)
                path.write_text(unsolved(read(f"{label}/{step}/goal.json")), encoding="ascii")
                report, item = inspect(path, task / step / "goal.json", prior, task / "base/goal.json",
                                       prepared, editor, loss)
                outputs.append(compare(label, step, arm, report, oracle))
                examples[loss].append(item)
    return "\n".join(outputs), examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--editor", choices=("neovim", "vscode"))
    parser.add_argument("--vsix", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if bool(args.vsix) != (args.editor == "vscode"):
        parser.error("supply --vsix only and always with --editor vscode")
    pilot.review(read("trials.json"), read("oracle.json"), verify())
    prepared = args.prepared.resolve()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        editor = None
        if args.editor:
            editor = changes.Editor(args.editor, folder, prepared, server=ROOT,
                                    vsix=args.vsix.resolve() if args.vsix else None)
        try:
            table, examples = collect(prepared, editor.cases if editor else folder, editor)
        finally:
            if editor:
                editor.stop()
    print(table, flush=True)
    if args.check:
        require(table in (HERE / "DIAGNOSIS.md").read_text(), "outdated diagnosis")
    review, packets = Review.load(), []
    with workspace(review) as ws:
        for cases in examples.values():
            require(len(cases) == 8, "expected eight cases for each judgment")
            for item, result in zip(cases, run(ws, cases), strict=True):
                require(result["approved"], result.get("reason"))
                packets.append((item, pack(item, result)))
    with workspace(review) as ws:
        audit(ws, packets)
    print(args.editor or "cli", "8 repairs, 8 conflicts, 16 packets audited")


if __name__ == "__main__":
    main()
