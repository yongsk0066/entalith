"""One serial analysis channel, newest pending text per open document."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from itertools import count

_turns = count()


def _future():
    return asyncio.get_running_loop().create_future()


@dataclass
class Job:
    run: Callable[[], Awaitable]
    reply: asyncio.Future = field(default_factory=_future)
    waiting: int = 0
    turn: int = 0

    async def foreground(self):
        if not self.waiting:
            self.turn = next(_turns)
        self.waiting += 1
        try:
            # The pump owns the worker, even when every waiter goes away.
            return await asyncio.shield(self.reply)
        finally:
            self.waiting -= 1


class AnalysisQueue:
    """Up to 32 document keys and one preview, plus a single active call.

    A replacement keeps its queue position. After four overtakes serve
    the oldest pending key even under continuous foreground traffic.
    """

    overtakes = 4

    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.pending: dict[object, Job] = {}
        self.pump: asyncio.Task | None = None

    def submit(self, key, action) -> Job:
        if old := self.pending.get(key):
            old.reply.set_result(None)
        elif len(self.pending) >= 33:
            raise RuntimeError("analysis queue is full")
        job = self.pending[key] = Job(action)
        if self.pump is None or self.pump.done():
            self.pump = asyncio.create_task(self._drain())
        return job

    def drop(self, key):
        if job := self.pending.pop(key, None):
            job.reply.set_result(None)

    async def _drain(self):
        streak = 0
        while self.pending:
            first = key = next(iter(self.pending))
            if streak < self.overtakes:
                key = min((k for k, job in self.pending.items() if job.waiting),
                          key=lambda k: self.pending[k].turn, default=first)
            streak = streak + 1 if key != first else 0
            job = self.pending.pop(key)
            try:
                result = await job.run()
            except asyncio.CancelledError:
                job.reply.cancel()
                raise
            except Exception as exc:
                if not job.reply.done():
                    job.reply.set_exception(exc)
            else:
                if not job.reply.done():
                    job.reply.set_result(result)

    async def query(self, text, selected=None, *, compact=True):
        """A preview has one consumer. Drop queued calls or drain a late line."""
        key = object()
        job = self.submit(key, lambda: self.analyzer.query(text, selected, compact=compact))
        try:
            return await job.foreground()
        finally:
            self.drop(key)
            job.reply.cancel()

    async def close(self):
        for job in self.pending.values():
            job.reply.cancel()
        self.pending.clear()
        if self.pump is not None:
            self.pump.cancel()
            await asyncio.gather(self.pump, return_exceptions=True)
        await self.analyzer.close()
