"""Test-only transport for delayed *real* answers. Never installed as a server."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from frontend import Analyzer, Prepared
from replay import Review, installation
from server.protocol import send, stream
from server.session import CAPABILITIES, Session
from server.submission import Runner, invoke


class DelayedAnalyzer(Analyzer):
    async def query(self, text, selected=None, *, compact=False):
        gate = HOME / "hold-preview"
        if selected is None or not gate.exists():
            return await super().query(text, selected, compact=compact)
        reader = self.worker.stdout
        receive = reader.readline

        async def delayed():
            # The worker has the request. Hold the read, then drain exactly
            # its actual reply, even after cancellation by the editor.
            (HOME / "written").touch()
            deadline = time.monotonic() + 18
            while gate.exists():
                # A separate client process removes this file. Fail before
                # the analyzer's 20-second read timeout for a useful error.
                if time.monotonic() > deadline:
                    raise RuntimeError("unreleased preview control")
                await asyncio.sleep(.01)
            line = await receive()
            (HOME / "drained").touch()
            return line

        with patch.object(reader, "readline", delayed):
            return await super().query(text, selected, compact=compact)


class Held(Runner):
    async def run(self, data):
        gate = HOME / "hold"
        (HOME / "running").write_text(str(time.monotonic()))
        try:
            if (HOME / "fail").exists():
                await invoke([sys.executable, "-ISB", "-c", "raise SystemExit(71)"], HOME)
            result = await super().run(data)
            if gate.exists():
                if result.report["status"] != "ACCEPTED":
                    raise RuntimeError("late control needs a genuine success")
                (HOME / "ready").write_text(result.report["inputs_sha256"])
                end = time.monotonic() + 90
                while gate.exists():
                    try:
                        if (HOME / "interrupt").exists():
                            (HOME / "interrupt").unlink()
                            self.analyzer.worker.kill()
                        await asyncio.sleep(.02)
                    except asyncio.CancelledError:
                        # Model an uncooperative worker even after cancellation.
                        pass
                    if time.monotonic() > end:
                        raise RuntimeError("unreleased control")
                (HOME / "late").write_text(result.report["inputs_sha256"])
            return result
        finally:
            (HOME / "running").unlink(missing_ok=True)


class DelayedSession(Session):
    """Exercise the last client check even after the server has resolved a real choice."""

    def notify(self, method, params):
        if method == "textDocument/didSave" and (HOME / "change-save").exists():
            (HOME / "change-save").unlink()
            params = dict(params, text="mismatching save control")
        return super().notify(method, params)

    async def execute(self, request, params):
        resolving = params.get("command") == "entalith.resolveRepair"
        stop = HOME / "lose-worker"
        if resolving and stop.exists():
            stop.unlink()
            worker = self.docs.analyzer.worker
            worker.kill()
            await worker.wait()
        result = await super().execute(request, params)
        gate = HOME / "hold-edit"
        if resolving and gate.exists():
            (HOME / "resolved").write_text(result["report"]["proposed_sha256"])
            end = time.monotonic() + 90
            while gate.exists():
                if time.monotonic() > end:
                    raise RuntimeError("unreleased edit control")
                await asyncio.sleep(.02)
        return result


async def start():
    installation_copy = HOME / "review-copy"
    review = Review.load(installation_copy) if installation_copy.exists() else Review.load()
    if (HOME / "without-review").exists():
        CAPABILITIES.pop("experimental")
    elif (HOME / "without-changes").exists():
        CAPABILITIES["experimental"]["entalith"].pop("changes")
        CAPABILITIES["experimental"]["entalith"].pop("impact")
    elif (HOME / "without-attachment").exists():
        CAPABILITIES["experimental"]["entalith"].pop("attachment")
    prefix = installation(None, review)
    analyzer = DelayedAnalyzer(Prepared.load(review, Path((HOME / "prepared").read_text()), prefix))
    runner = Held(review, prefix, None)
    runner.analyzer = analyzer
    await analyzer.start()
    session = DelayedSession(analyzer, runner, send)
    session.docs.health()
    (HOME / "started").write_text(str(os.getpid()))
    try:
        return await session.serve(stream())
    finally:
        (HOME / "stopped").touch()


if __name__ == "__main__":
    HOME = Path(sys.argv[1])
    raise SystemExit(asyncio.run(start()))
