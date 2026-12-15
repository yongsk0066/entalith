"""Challenge resolved edits in real clients, including the last delivery interval."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from run import ROOT, apply, digest, propose, require, tasks, write
from replay import Review
from client import Editor, wait_for


def exercise(e):
    task = next(t for t in tasks() if t.name == "factor")
    file = e.cases / "factor.ent"
    write(file, task.initial)
    e.call("open", name="factor")
    e.call("symbols")
    goal = e.cases / "factor.json"
    gate, ready = e.home / "hold-edit", e.home / "resolved"
    for fault in ("external", "review", "cancel", "worker"):
        offer, report = propose(e, task, True)
        option, = report["proposals"]
        if fault == "worker":
            (e.home / "lose-worker").touch()
            refused = apply(e, offer, option)
            require(not (e.home / "lose-worker").exists(), "no interruption")
        else:
            gate.touch()
            try:
                job = e.request_edit("apply", offer=offer, proposal=option["id"])
                wait_for(ready.exists, note="unresolved edit")
                require(ready.read_text() == option["proposed_sha256"], "wrong delayed reply")
                ready.unlink()
                if fault == "cancel":
                    e.call("cancel")
                else:
                    # Change and restore the same goal bytes at a new file identity
                    # after the server already resolved and consumed this selection.
                    path = goal if fault == "external" else e.home / "review-copy/review/inputs.toml"
                    original = path.read_bytes()
                    path.write_bytes(original + b" ")
                    other = e.cases / "replacement"
                    other.write_bytes(original)
                    other.replace(path)
            finally:
                gate.unlink(missing_ok=True)
            refused = e.result(job)
        require("error" in refused, refused)
        require(file.read_bytes() == task.initial.encode() and e.call("text") == task.initial, "late edit")
        require(goal.read_bytes() == task.goal, "goal changed")
        print(e.kind, fault, refused["error"], flush=True)
        e.call("symbols")
    offer, report = propose(e, task, True)
    option, = report["proposals"]
    require(apply(e, offer, option).get("result") == digest(task.manual.encode()), "no recovery")
    require(e.call("text") == task.manual, "wrong post-interruption edit")
    require("error" in apply(e, offer, option), "reused selection")
    e.call("undo")
    require(e.call("text") == task.initial and file.read_bytes() == task.initial.encode(), "split undo")
    e.call("close")

    reader = next(t for t in tasks() if t.name == "cover")
    raw = reader.initial.rstrip("\n").replace("\n", "\r\n")
    source = e.cases / "crlf.ent"
    write(source, raw)
    e.call("open", name="crlf")
    e.call("symbols")
    attempt = e.result(e.request_edit("preview", selection={"expect": "reader17"}))
    result = attempt["result"]
    chosen = result["report"]["proposals"][0]
    require(apply(e, result["offer"], chosen).get("result") == chosen["proposed_sha256"], "CRLF edit")
    require(source.read_bytes() == raw.encode(), "unrequested save")
    edited = e.call("text")
    require(not edited.endswith("\n") and "\n" not in edited.replace("\r\n", ""), "line endings")
    require(e.call("save") and source.read_bytes() == edited.encode(), "wrong saved bytes")
    require(digest(source.read_bytes()) == chosen["proposed_sha256"], "unexpected source digest")
    e.call("close")
    require(not list(e.home.rglob("*.vproof")), "a repair wrote a proof")
    print(e.kind, "fresh recovery, single undo and CRLF", chosen["proposed_sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("client", choices=("neovim", "vscode"))
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    args = p.parse_args()
    # Only mutate disposable copies, even when testing a review change.
    root = args.work.resolve() / "review-copy"
    root.mkdir(parents=True)
    for path in (*Review.load().sources, "review/inputs.toml"):
        dest = root / path
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes((ROOT / path).read_bytes())
    editor = Editor(args.client, args.work.resolve(), args.prepared.resolve())
    try:
        exercise(editor)
    finally:
        editor.stop()


if __name__ == "__main__":
    main()
