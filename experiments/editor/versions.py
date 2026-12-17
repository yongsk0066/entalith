"""Exercise both directions of version skew with the public 0.9.0 language server."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changes import ROOT, Editor, apply, check_installation, copy, preview, refresh_input, require


def unavailable(editor, step):
    source, saved, selection = refresh_input(editor, step)
    first = preview(editor, selection)
    if step == "one":
        # A real 0.9 server has comparison but no refresh.
        require("matching server" in first.get("error", ""), first)
    else:
        # A separate test server offers refresh but withholds attachment delivery.
        offer = first["result"]
        item, = offer["report"]["attachments"]
        req = editor.request_edit("apply", offer=offer["offer"], proposal=item["id"])
        require("entalith-repair" in editor.result(req).get("error", ""), "attachment reached the buffer")
    require(editor.call("text").encode("ascii") == source.read_bytes() == saved, "changed earlier proof")


def check(editor, label, client):
    if label == "without-attachment":
        (editor.home / label).touch()
        unavailable(editor, "two")
    elif label == "new-client":
        unavailable(editor, "one")
    # The comparison operation common to both versions must still work.
    selection = copy(editor, "one")
    check_installation(editor)
    if editor.kind == "vscode":
        package = json.loads((client / "editors/vscode/package.json").read_bytes())
        require(editor.call("installation")["version"] == package["version"], "wrong extension")
    offer = preview(editor, selection)["result"]
    report = offer["report"]
    require(report["approved"] is False and report["impact"]["question_changed"], "not a comparison")
    proposal = report["proposals"][0]
    require("result" in apply(editor, offer), "cannot apply ordinary proposal")
    editor.call("save")
    source = (editor.cases / "edit.ent").read_bytes()
    require(sha256(source).hexdigest() == proposal["proposed_sha256"], "different saved proposal")
    verified = editor.result(editor.begin(expect=selection["expect"]))["report"]
    require(verified["approved"] is True and verified["status"] == "ACCEPTED"
            and verified["source_sha256"] == proposal["proposed_sha256"]
            and verified["goal_sha256"] == report["goal_sha256"], "unverified saved edit")
    return json.dumps(verified, sort_keys=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("editor", choices=("vscode", "neovim"))
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--prior", type=Path, nargs=2, required=True, metavar=("ROOT", "PREPARED"))
    p.add_argument("--vsix", type=Path, nargs=2, metavar=("RELEASE", "DEVELOPMENT"))
    args = p.parse_args()
    if (args.editor == "vscode") != bool(args.vsix):
        p.error("supply both extensions only for VS Code")
    prior, earlier = (v.resolve() for v in args.prior)
    current, work = args.prepared.resolve(), args.work.resolve()
    require(prior != ROOT and earlier != current and (prior / "review/inputs.toml").read_bytes()
            == (ROOT / "review/inputs.toml").read_bytes(), "expected separate installations under one review")
    old = new = None
    if args.vsix:
        old, new = (p.resolve() for p in args.vsix)
        for path, name in ((old, "application/SHA256SUMS"), (new, "handoff/editor.sha256")):
            hashes = [row.split()[0] for row in (ROOT / "experiments" / name).read_text().splitlines()
                      if row.endswith(".vsix")]
            require(hashes == [sha256(path.read_bytes()).hexdigest()], "wrong VSIX")
    work.mkdir()
    results = []
    for label, client, vsix, server, built in (
        ("new-client", ROOT, new, prior, earlier),
        ("old-client", prior, old, ROOT, current),
        ("without-attachment", ROOT, new, None, current),
    ):
        editor = Editor(args.editor, work / label, built, vsix=vsix, server=server, client_root=client)
        try:
            results.append(check(editor, label, client))
            print(label, editor.version, sha256(results[-1].encode()).hexdigest(), flush=True)
        finally:
            editor.stop()
    require(len(set(results)) == 1, "different proof reports under version skew")


if __name__ == "__main__":
    main()
