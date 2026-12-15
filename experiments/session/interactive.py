"""Rotate scheduling and encoding independently over framed, production LSP traffic."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import platform
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT / "tests")]
from dense import dense
from frontend import Analyzer, Prepared
from lsp_client import Wire
from replay import Review, digest, installation
from workload import canonical, require

ARMS = ("fair-compact", "fifo-full", "fair-full", "fifo-compact")
LARGE, _ = dense()
SMALL = (ROOT / "contracts/paused.ent").read_text()
TEXT = "textDocument/"


async def frame_sizes(review, prepared):
    """Observe the worker channel before Python reconstructs public token spans."""
    analyzer = Analyzer(Prepared.load(review, prepared, installation(None, review)))
    result = {}
    try:
        await analyzer.start()
        worker = analyzer.worker
        for name, text in (("dense", LARGE), ("small", SMALL)):
            full = await analyzer.query(text)
            require(full == await analyzer.query(text, compact=True), "analysis drift")
            sizes = {}
            for key in ("full", "compact"):
                message = dict(text=text, selected=None, compact=key == "compact")
                worker.stdin.write(canonical(message) + b"\n")
                await worker.stdin.drain()
                frame = await asyncio.wait_for(worker.stdout.readline(), timeout=20)
                require(json.loads(frame)["approved"] is False, "analysis failed")
                sizes[key] = len(frame)
            result[name] = sizes
    finally:
        await analyzer.close()
    return result


def launch(folder, prepared, arm):
    if arm == "fair-compact":
        return Wire(folder, "--prepared", prepared)
    return Wire(folder, command=[sys.executable, "-ISB", HERE / "queue_control.py", arm,
                                 "--prepared", prepared])


def once(folder, prepared, arm, repeats):
    docs = [dict(uri=(folder / f"task{i}.ent").as_uri(), version=0) for i in range(32)]
    start = perf_counter_ns()
    wire = launch(folder, prepared, arm)

    def name(i):
        return f"T{i:02d}{docs[i]['version']:03d}"

    def body(i):
        template, original = (SMALL, "Reader") if i == 31 else (LARGE, "Ledger")
        return template.replace("module " + original, "module " + name(i), 1)

    def edit(i):
        docs[i]["version"] += 1
        wire.notify(TEXT + "didChange", dict(textDocument=docs[i], contentChanges=[dict(text=body(i))]))

    def ask(i):
        return wire.send(TEXT + "documentSymbol", dict(textDocument=docs[i]))

    def check(i, request):
        response = wire.receive(request)
        require(response["result"][0]["name"] == name(i), (i, "stale symbols"))
        diag = next(x["params"] for x in reversed(wire.log) if x["method"] == TEXT + "publishDiagnostics"
                    and x["params"]["uri"] == docs[i]["uri"])
        require(diag["version"] == docs[i]["version"], (i, "stale diagnostic"))
        issues = diag["diagnostics"]
        require((len(issues) == 1 and "Reader.Right" in issues[0]["message"]) if i == 31
                else not issues, (i, "wrong diagnosis"))

    def burst():
        before = perf_counter_ns()
        for i in range(31):
            edit(i)
        entered = perf_counter_ns()
        edit(31)
        foreground = ask(31)
        rest = [ask(i) for i in range(31)]
        check(31, foreground)
        seen = perf_counter_ns()
        for i, request in enumerate(rest):
            check(i, request)
        done = perf_counter_ns()
        return [(t - before) // 1000 for t in (entered, seen, done)]

    try:
        wire.call("initialize", {"capabilities": {}})
        wire.notify("initialized", {})
        startup = (perf_counter_ns() - start) // 1000
        for i, doc in enumerate(docs):
            wire.notify(TEXT + "didOpen", dict(textDocument=dict(doc, languageId="entalith", text=body(i))))
        for i in range(32):
            check(i, ask(i))
        samples = [burst() for _ in range(repeats)]
        for i in range(32):
            edit(i)
        request = ask(31)
        wire.notify("$/cancelRequest", dict(id=request))
        result = wire.receive(request)
        cancelled = result.get("error", {}).get("code") == -32800
        require(cancelled or result["result"][0]["name"] == name(31), "unexpected cancellation")
        for _ in range(20):
            edit(31)
        check(31, ask(31))
        for i, job in enumerate([ask(j) for j in range(31)]):
            check(i, job)
    finally:
        wire.stop()
    require(sorted(wire.replies) == list(range(1, wire.seq+1)), "lost or duplicate reply")
    while not wire.queue.empty():
        remaining = wire.queue.get_nowait()
        require(remaining is None or "id" not in remaining, "late response at shutdown")
    return dict(arm=arm, startup_us=startup, samples_us=samples, replies=wire.seq, cancelled=cancelled)


def run(args):
    review = Review.load()
    require(args.rounds > 0 and args.repeats > 0, "positive repetitions required")
    header = dict(format="entalith.interactive/1", review=review.identity, os=platform.system(),
                  arch=platform.machine(), python=platform.python_version(), rounds=args.rounds,
                  repeats=args.repeats, large=digest(LARGE.encode()), small=digest(SMALL.encode()),
                  frame_bytes=asyncio.run(frame_sizes(review, args.prepared.resolve())))
    with args.output.open("x") as stream:
        print(json.dumps(header), file=stream, flush=True)
        for i in range(args.rounds):
            j = i % len(ARMS)
            for arm in ARMS[j:] + ARMS[:j]:
                with tempfile.TemporaryDirectory() as tmp:
                    trial = once(Path(tmp), args.prepared.resolve(), arm, args.repeats)
                    print(json.dumps(dict(round=i+1, **trial)), file=stream, flush=True)
                    print(i+1, arm, trial["replies"], trial["samples_us"][0], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--rounds", type=int, default=8)
    p.add_argument("--repeats", type=int, default=6)
    run(p.parse_args())
