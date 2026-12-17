"""Inspect a changed premise and repair a saved file in the installed client."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import Editor, ROOT

APP = ROOT / "experiments/application"


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def copy(editor, step):
    name = "edit" if step == "one" else "loss"
    action = "repair" if step == "one" else "loss"
    shutil.copyfile(ROOT / f"contracts/changes/registry-{action}.ent", editor.cases / (name + ".ent"))
    base = editor.cases / "earlier.ent"
    if not base.exists():
        shutil.copyfile(APP / "submissions/registry-ent-base/proof.ent", base)
    editor.call("open", name=name)
    editor.call("symbols")
    return dict(expect=str(APP / "registry" / step / "goal.json"), previous=str(base),
                previousExpect=str(APP / "registry/base/goal.json"), generate=True)


def preview(editor, selection):
    return editor.result(editor.request_edit("preview", selection=selection))


def apply(editor, offer):
    choice = offer["report"]["proposals"][0]["id"]
    return editor.result(editor.request_edit("apply", offer=offer["offer"], proposal=choice))


def address(editor):
    src = ROOT / "contracts/address/Seam.ent"
    shutil.copyfile(src, editor.cases / src.name)
    editor.call("open", name="Seam")
    editor.call("symbols")
    editor.diagnostics("import address requires a project")
    line = next(i for i, row in enumerate(src.read_text().splitlines()) if "using certify" in row)
    require(editor.call("definition", line=line, col=28) == [4], "wrong graph definition")
    require("trace" in editor.call("completion", line=line, col=28), "missing graph completion")
    editor.call("change", text=src.read_text().replace("point 0 0 0", "point 0 n0 0"))
    editor.diagnostics("use 0 for zero")
    editor.call("change", text=src.read_text())
    editor.call("save")
    editor.diagnostics("import address requires a project")


def impact(editor, prepared):
    for src in (ROOT / "contracts/board").iterdir():
        if src.is_file():
            shutil.copyfile(src, editor.cases / src.name)
    prior = editor.home / "board.vproof"
    manifest = editor.cases / "project.json"
    expect = ROOT / "goals/board/roots.json"
    subprocess.check_output([ROOT / "bin/entalith", "project", manifest, "--expect", expect, "--bundle", prior])
    provider = editor.cases / "Board.ent"
    provider.write_text(provider.read_text().replace("at 42", "at 43"))
    editor.call("open", name="Alarm")
    editor.call("symbols")
    editor.diagnostics("borrow needs the project context")
    selection = dict(project=str(manifest), expect=str(expect), previous=str(prior))
    prediction = editor.result(editor.begin("impact", replay=False, **selection))["report"]
    reference = json.loads(subprocess.check_output([
        ROOT / "bin/entalith-repair", "--project", manifest, "--expect", expect,
        "--previous", prior, "--prepared", prepared, "--json"]))
    code = reference.pop("code")
    require(code == 0 and prediction["forecast"] == reference, "prediction disagrees with CLI")
    require(not prediction["approved"] and not prediction.get("comparison"), prediction)
    actual = editor.result(editor.begin("impact", replay=True, **selection))["report"]
    after = actual["comparison"]
    require(not actual["approved"] and actual["forecast"] == reference
            and after["failed_roots"] == ["Alarm", "Service"]
            and after["unchanged_rechecked"] == ["Pulse"]
            and after["first"]["premise"] == "Board.reading"
            and after["first"]["declaration"]["span"]["line"] == 14
            and not after["missed"] and not after["excess"], actual)
    editor.diagnostics("borrow needs the project context")
    print("Project prediction, saved replay and first broken import", after["first"], flush=True)


def repair(editor, prepared):
    selection = copy(editor, "one")
    source = editor.cases / "edit.ent"
    earlier = Path(selection["previous"])
    initial = preview(editor, selection)["result"]
    baseline = earlier.read_bytes()
    earlier.write_bytes(baseline + b"\n")
    earlier.write_bytes(baseline)
    stale = apply(editor, initial)
    require("error" in stale, stale)
    require(editor.call("text") == source.read_text(), "applied an expired preview")
    offer = preview(editor, selection)["result"]
    report = offer["report"]
    require(report["approved"] is False and report["impact"]["question_changed"], report)
    reference = json.loads(subprocess.check_output([
        ROOT / "bin/entalith-repair", source, "--generate", "--expect", selection["expect"],
        "--previous", earlier, "--previous-expect", selection["previousExpect"],
        "--prepared", prepared, "--json"]))
    for field in ("impact", "notes", "proposals", "goal_sha256"):
        require(report[field] == reference[field], f"CLI and LSP differ on {field}")
    require("Previous witness fails equation" in report["notes"][0], report["notes"])
    result = apply(editor, offer)
    require("result" in result, result)
    editor.call("save")
    proposed = report["proposals"][0]["proposed_sha256"]
    require(sha256(source.read_bytes()).hexdigest() == proposed, "wrong repair bytes")
    verified = editor.result(editor.begin(expect=selection["expect"]))
    require(verified.get("report", {}).get("approved") is True, verified)
    loss = preview(editor, copy(editor, "two"))["result"]["report"]
    require(loss["obstruction"]["kind"] == "conflict" and not loss["approved"]
            and not loss["proposals"], loss)
    print("Address navigation, obsolete offer refused, repair and conflict", proposed, flush=True)
    return source, selection["expect"], verified["report"]


def refresh_input(editor, step):
    name = "refresh" + step
    source = editor.cases / (name + ".ent")
    base = (APP / "submissions/join-ent-base/proof.ent").read_bytes()
    source.write_bytes(base)
    editor.call("open", name=name)
    editor.call("symbols")
    selection = dict(expect=str(APP / "join" / step / "goal.json"), refresh=True,
                     previousExpect=str(APP / "join/base/goal.json"), generate=True)
    return source, base, selection


def refresh(editor, prepared):
    for step in ("one", "two"):
        source, base, selection = refresh_input(editor, step)
        offer = preview(editor, selection)["result"]
        report = offer["report"]
        cli = subprocess.run([ROOT / "bin/entalith-repair", source, "--refresh",
                              "--previous-expect", selection["previousExpect"], "--expect", selection["expect"],
                              "--prepared", prepared, "--json"], check=False, capture_output=True)
        require(cli.returncode == (0 if step == "one" else 2), cli)
        reference = json.loads(cli.stdout)
        del reference["code"]
        require(report == reference, "full CLI and editor reports differ on " + step)
        if step == "one":
            result = apply(editor, offer)
            require("result" in result and source.read_bytes() == base, result)
            editor.call("save")
            require(sha256(source.read_bytes()).hexdigest() == report["proposals"][0]["proposed_sha256"],
                    "different refresh bytes")
        else:
            item, = report["attachments"]
            result = editor.result(editor.request_edit("apply", offer=offer["offer"], proposal=item["id"]))
            require("result" in result and source.read_bytes() == base, result)
            raw = editor.call("attachment")
            require(sha256(raw.encode()).hexdigest() == item["proposed_sha256"] and
                    json.loads(raw) == report["obstruction"], "different JSON buffer")
    print("Full refresh reports match CLI. Repair saved and conflict opened separately.", flush=True)


def check_installation(editor):
    if editor.kind == "vscode":
        info = editor.call("installation")
        folder = (editor.home / "extensions").resolve()
        require(info["active"] and Path(info["path"]).is_relative_to(folder), info)
        print("Activated installed VSIX", info["version"], flush=True)


def run(args, name, prepared, root):
    editor = Editor(args.editor, args.work / name, prepared, vsix=args.vsix, server=root)
    print(name, editor.version, flush=True)
    try:
        if name == "current":
            address(editor)
            check_installation(editor)
            impact(editor, prepared)
            source, expect, report = repair(editor, prepared)
            refresh(editor, prepared)
        else:
            if name == "without-changes":
                (editor.home / name).touch()
            selection = copy(editor, "one")
            check_installation(editor)
            refused = preview(editor, selection)
            reason = "Review protocol" if name == "older" else "Change analysis"
            require(reason + " unavailable" in refused.get("error", ""), refused)
            unsupported = editor.result(editor.begin("impact", replay=False))
            require("unavailable" in unsupported.get("error", ""), unsupported)
            if name == "without-changes":
                ordinary = preview(editor, dict(expect=selection["expect"], generate=True))
                require(not ordinary["result"]["report"]["approved"], ordinary)
            print("Scoped fallback", reason, flush=True)
            return
    finally:
        editor.stop()
    bundle = args.work / "after.vproof"
    for mode, command in (("verify", [source, "--bundle", bundle]), ("audit", [bundle, "--source", source])):
        result = json.loads(subprocess.check_output([
            ROOT / "bin/entalith", mode, *command, "--expect", expect, "--json"]))
        require(result["approved"] and result["inputs_sha256"] == report["inputs_sha256"], result)
        print(mode, result["status"], result["bundle_sha256"], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("editor", choices=("neovim", "vscode"))
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--vsix", type=Path)
    p.add_argument("--previous", type=Path, nargs=2, metavar=("ROOT", "PREPARED"))
    args = p.parse_args()
    if (args.editor == "vscode") != bool(args.vsix):
        p.error("supply --vsix only and always for vscode")
    if args.vsix:
        args.vsix = args.vsix.resolve()
    args.work = args.work.resolve()
    args.work.mkdir()
    if args.previous:
        root, prepared = args.previous
        run(args, "older", prepared.resolve(), root.resolve())
    run(args, "without-changes", args.prepared.resolve(), None)
    run(args, "current", args.prepared.resolve(), ROOT)


if __name__ == "__main__":
    main()
