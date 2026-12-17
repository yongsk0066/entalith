"""Feedback in real Neovim clients on prewritten edits. No participant observations."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT / "experiments/editor")]
from changes import Editor, apply, preview
from meter import millis, require
from replay import Review, Workspace, installation
from versions import OLD, check


def prepare(root, previous=None):
    """Give both servers local dependencies. Exclude preparation from individual launches."""
    root.mkdir(mode=0o700)
    review = Review.load()
    prefix = installation(None, review)
    record = dict(review=review.identity, lean=review.lock["lean_commit"])
    builds = {"lean": ROOT, "entalith": ROOT}
    if previous is not None:
        old = check(previous)
        require(old["review"] == OLD and old["lean"] == record["lean"], "expected the pinned 0.8 release")
        builds["previous"] = previous
        record["previous"] = OLD
    for kind, build in builds.items():
        folder = root / kind
        start = clock()
        if kind == "lean":
            folder.mkdir()
            Workspace(review, folder, installed=prefix).stage("library.binary.View")
        else:
            subprocess.run([sys.executable, "-ISB", build / "bin/entalith-lsp", "prepare",
                            "--prepared", folder, "--lean-prefix", prefix], check=True, timeout=600)
        record[kind + "_ms"] = millis(start)
        record[kind + "_bytes"] = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    (root / "setup.json").write_text(json.dumps(record, sort_keys=True) + "\n")
    print(record)


def assertion(raw):
    """Print a diagnostic-only type annotation from the independent data."""
    goal = json.loads(raw)
    b, = goal["branches"]

    def number(bits):
        return int(bits[::-1], 2)

    def rows(name):
        return [number(w) for w in b[name]]

    epoch = goal["epoch"]
    answer = goal["answer"]
    inner = (f"⟨{epoch}, {b['id']}, {b['inputs']}, {rows('equations')}, {number(b['rhs'])}, "
             f"⟨{rows('project')}, {number(b['offset'])}⟩⟩")
    branch = f"⟨{inner}, ⟨{rows('observe')}, {number(b['bias'])}⟩⟩"
    return (f"\nexample : Entalith.Observation.Contract {epoch} {len(answer)} "
            f"{number(answer)} [{branch}] := Study.result\n")


def lean(folder, setup, earlier, updated, prior_goal, goal):
    """Each buffer includes the expected type. The source alone is sent afterwards."""
    previous = earlier.read_text()
    expected = assertion(goal.read_bytes())
    data = dict(changed=previous + expected)
    if updated:
        data.update(source=updated.read_text(), repaired=updated.read_text() + expected)
    (folder / "inputs.json").write_text(json.dumps(data))
    source = folder / "Study.lean"
    source.write_text(previous + assertion(prior_goal.read_bytes()))
    prefix = installation(None, Review.load())
    env = dict(PATH=str(prefix / "bin") + os.pathsep + os.environ["PATH"],
               HOME=str(folder), TMPDIR=str(folder), LEAN_PATH=str(setup / "lean"),
               LEAN_SYSROOT=str(prefix), LANG="en_US.UTF-8")
    p = subprocess.run(["nvim", "--headless", "-i", "NONE", "-u", "NONE", "-n", "-l", HERE / "lean.lua"],
                       env=env, cwd=folder, timeout=240, capture_output=True)
    require(p.returncode == 0, p.stderr[-1600:])
    if updated:
        require(source.read_bytes() == updated.read_bytes(), "edited Lean source")
    stats = json.loads((folder / "feedback.json").read_bytes())
    require(stats["changed"]["version"] > stats["initial"]["version"], stats)
    return stats, source if updated else None


def entalith(folder, setup, earlier, model, updated, prior_goal, goal, generate):
    """Run the shipping server directly. Reject a result with the wrong edit or authority."""
    start = clock()
    editor = Editor("neovim", folder / "nvim", setup / "entalith", server=ROOT)
    source = editor.cases / "current.ent"
    try:
        shutil.copyfile(earlier, source)
        editor.call("open", name="current")
        editor.call("symbols")
        editor.diagnostics()
        result = dict(initial=dict(ms=millis(start)), client=editor.version)
        start = clock()
        editor.call("change", text=model.read_text())
        editor.call("save")
        editor.call("symbols")
        issues = editor.diagnostics("requires Aligned")
        broken = next(issue for issue in issues if "requires Aligned" in issue["text"])
        result["changed"] = dict(ms=millis(start), line=broken["line"] + 1)
        start = clock()
        selection = dict(expect=str(goal), previous=str(earlier),
                         previousExpect=str(prior_goal), generate=generate)
        reply = preview(editor, selection)
        require("result" in reply, reply)
        offer = reply["result"]
        report = offer["report"]
        branch, = report["impact"]["branches"]
        proposals = report["proposals"]
        require(not report["approved"] and report["impact"]["question_changed"], "unexpected authority")
        result["proposal"] = dict(ms=millis(start), offered=len(proposals),
                                  changed=branch["changed"][0]["row"], domain=branch["domain"],
                                  conflict=bool(report["obstruction"]), selected=0)
        if not generate:
            require(not proposals and not report["obstruction"], "generation in diagnostic-only arm")
        if updated:
            start = clock()
            if generate:
                candidate, = proposals
                require("result" in apply(editor, offer), "proposal not applied")
                result["proposal"]["selected"] = 1
                expected = candidate["proposed_sha256"]
            else:
                editor.call("change", text=updated.read_text())
                expected = sha256(updated.read_bytes()).hexdigest()
            editor.call("symbols")
            editor.diagnostics()
            editor.call("save")
            require(sha256(source.read_bytes()).hexdigest() == expected, "wrong saved source")
            result["repaired"] = dict(ms=millis(start))
            return result, source
        if generate:
            require(not proposals and report["obstruction"]["kind"] == "conflict", "unsupported loss")
            samples = report["obstruction"]["samples"]
            pair = {side: dict(id=s["branch"], bits=s["input"])
                    for side, s in zip(("left", "right"), samples, strict=True)}
            target = folder / "candidate.json"
            target.write_text(json.dumps(pair))
            return result, target
        return result, None
    finally:
        editor.stop()
