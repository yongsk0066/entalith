"""Test-only transport for delayed *real* answers. Never installed as a server."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from frontend import Analyzer, Prepared
from replay import Review, installation
from server.protocol import send, stream
from server.session import Session
from server.submission import Runner, invoke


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


async def start():
    review = Review.load()
    prefix = installation(None, review)
    analyzer = Analyzer(Prepared.load(review, Path((HOME / "prepared").read_text()), prefix))
    runner = Held(review, prefix, None)
    runner.analyzer = analyzer
    await analyzer.start()
    session = Session(analyzer, runner, send)
    session.docs.health()
    (HOME / "started").write_text(str(os.getpid()))
    try:
        return await session.serve(stream())
    finally:
        (HOME / "stopped").touch()


if __name__ == "__main__":
    HOME = Path(sys.argv[1])
    raise SystemExit(asyncio.run(start()))
