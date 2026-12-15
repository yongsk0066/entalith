"""Two real buffers. Force overlap, cancellation in flight, and a mismatched save."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "experiments/editor"), str(ROOT / "tools")]
from client import Editor, wait_for
from replay import Review, digest


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def cross(e, packet):
    q, home = e.call, e.home
    selection = {"expect": "reader17"}
    q("open", name="covered")
    require("answer" in q("symbols"), "missing proof in A")
    gate = home / "hold"
    gate.touch()
    try:
        verify = e.begin(**selection, bundle=str(packet))
        wait_for((home / "running").exists, 20, "A did not start")
        q("open", name="reader")
        e.diagnostics("Reader.Right", "analysis")
        other = e.request_edit("preview", selection=selection)
        offer = e.result(other)["result"]
        require(offer["report"]["proposals"] and not offer["report"]["approved"], "missing preview")
        require((home / "running").exists() and not packet.exists(), "preview waited for verification")
        print(e.kind, "B preview during A verification", flush=True)
    finally:
        gate.unlink(missing_ok=True)
    result = e.result(verify)["report"]
    require(result["approved"] and result["bundle_sha256"] == digest(packet.read_bytes()), "A packet")
    hold = home / "hold-preview"
    hold.touch()
    try:
        b = e.request_edit("preview", selection=selection)
        wait_for((home / "written").exists, 8, "no request at analyzer")
        q("cancel")
        require("error" in e.result(b), "preview survived cancellation")
        require(not (home / "drained").exists(), "client waited for the drain")
    finally:
        hold.unlink(missing_ok=True)
    wait_for((home / "drained").exists, 8, "late response not drained")
    resumed = e.result(e.request_edit("preview", selection=selection))["result"]
    require(resumed["offer"] != offer["offer"] and resumed["report"] == offer["report"], "reply mismatch")
    q("open", name="covered")
    require("ACCEPTED" in q("hover", line=10, col=53), "A lost an unrelated approval")
    print(e.kind, "cancelled B, drained reply, A remains approved", flush=True)

    q("open", name="reader")
    text = q("text")
    q("change", text=text.replace("left;", "😀;"))
    e.diagnostics("expected ASCII")
    q("undo")
    e.diagnostics("Reader.Right")
    require(q("text") == text, "undo changed bytes")
    changed = text + "-- new edit\n"
    q("change", text=changed)
    q("symbols")
    control = home / "change-save"
    control.touch()
    require(q("save"), "client did not save")
    wait_for(lambda: not control.exists(), 8, "no save notification")
    refused = e.result(e.begin("check", **selection))
    require("save differs" in refused.get("error", ""), ("verification after disagreement", refused))
    q("change", text=text)
    e.diagnostics("Reader.Right", "analysis")
    require(q("save"), "could not resynchronize")
    fresh = e.result(e.request_edit("preview", selection=selection))
    require(fresh["result"]["report"]["proposals"], "full replacement did not recover")
    q("close")
    q("open", name="reader")
    e.diagnostics("Reader.Right", "analysis")
    require(q("text") == text, "reopen changed text")
    print(e.kind, "Unicode recovery, undo, save refusal, full replacement and reopen", flush=True)


def main(args):
    e = Editor(args.client, args.work.resolve(), args.prepared.resolve())
    packet = e.home / "reader.vproof"
    try:
        cross(e, packet)
    finally:
        e.stop()
    audit = json.loads(subprocess.check_output([ROOT / "bin/entalith", "audit", packet, "--json",
                                               "--source", e.cases / "covered.ent", "--expect", "reader17"]))
    require(audit["approved"] and audit["status"] == "AUDITED", "cold audit failed")
    print(e.kind, e.version, Review.load().identity, "AUDITED", audit["bundle_sha256"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("client", choices=["neovim", "vscode"])
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", required=True, type=Path)
    main(p.parse_args())
