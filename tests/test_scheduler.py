"""Deterministic ordering, cancellation and recovery on the serial analysis channel."""
from __future__ import annotations

import asyncio
from functools import partial
from itertools import permutations
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from server.documents import Documents
from server.scheduler import AnalysisQueue


class Worker:
    def __init__(self):
        self.entered, self.release = asyncio.Event(), asyncio.Event()
        self.calls = []
        self.closed = False

    async def query(self, text, selected=None, *, compact=False):
        self.calls.append(text)
        if text.startswith("hold"):
            self.entered.set()
            await self.release.wait()
        if text.endswith("error"):
            raise RuntimeError("analysis failed")
        return text

    async def close(self):
        self.closed = True


class Scheduling(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = Worker()
        self.queue = AnalysisQueue(self.engine)
        self.addAsyncCleanup(self.queue.close)

    def send(self, key, text):
        return self.queue.submit(key, lambda: self.engine.query(text))

    async def block(self):
        job = self.send("active", "hold")
        await asyncio.wait_for(self.engine.entered.wait(), 2)
        return job

    async def test_promotion_and_replacement(self):
        active = await self.block()
        old = self.send(1, "stale")
        background = self.send(2, "background")
        new = self.send(1, "new")
        self.assertIsNone(await old.foreground())
        waiters = [asyncio.create_task(self.send(i, str(i)).foreground()) for i in range(3, 13)]
        await asyncio.sleep(0)
        self.engine.release.set()
        self.assertEqual(await asyncio.gather(*waiters), list(map(str, range(3, 13))))
        self.assertEqual([active.reply.result(), new.reply.result(), background.reply.result()],
                         ["hold", "new", "background"])
        self.assertEqual(self.engine.calls,
                         ["hold", "3", "4", "5", "6", "new", "7", "8", "9", "10", "background", "11", "12"])

    async def test_bound_and_drop(self):
        await self.block()
        for i in range(33):
            self.send(i, "queued")
        with self.assertRaisesRegex(RuntimeError, "full"):
            self.send(33, "overflow")
        self.send(0, "replacement")
        for i in range(33):
            self.queue.drop(i)
        self.engine.release.set()
        self.assertEqual(await self.queue.query("next", None), "next")
        self.assertEqual(self.engine.calls, ["hold", "next"])

    async def test_concurrent_queries_keep_foreground_arrival_order(self):
        await self.block()
        pending = [self.send(i, str(i)) for i in range(4)]
        observers = [asyncio.create_task(job.foreground()) for job in reversed(pending)]
        await asyncio.sleep(0)
        self.engine.release.set()
        await asyncio.gather(*observers)
        self.assertEqual(self.engine.calls, ["hold", "3", "2", "1", "0"])

    async def test_every_foreground_order_through_five_keys(self):
        trials = 0
        for n in range(1, 6):
            for size in range(n+1):
                for order in permutations(range(n), size):
                    self.engine.entered.clear()
                    self.engine.release.clear()
                    self.engine.calls.clear()
                    await self.block()
                    batch = [self.send(i, str(i)) for i in range(n)]
                    waiters = [asyncio.create_task(batch[i].foreground()) for i in order]
                    await asyncio.sleep(0)
                    self.engine.release.set()
                    await self.queue.pump
                    await asyncio.gather(*waiters)
                    # With at most five keys, even four overtakes leave one key.
                    expected = [*order, *(i for i in range(n) if i not in order)]
                    self.assertEqual(self.engine.calls, ["hold", *map(str, expected)])
                    trials += 1
        self.assertEqual(trials, 414)

    async def test_turns_under_continuous_foreground_load(self):
        # Keep one extra foreground request arriving while the newest of
        # 33 pending keys waits. Each promotion must leave its old slot free.
        await self.block()
        key = 32
        seen, waiters = [], []

        async def serve(i):
            seen.append(i)
            if key in self.queue.pending and (i == 0 or i > key) and len(waiters) < 200:
                new = key + len(waiters) + 1
                job = self.queue.submit(new, partial(serve, new))
                waiters.append(asyncio.create_task(job.foreground()))
                await asyncio.sleep(0)

        for i in range(key + 1):
            self.queue.submit(i, partial(serve, i))
        self.engine.release.set()
        await self.queue.pump
        await asyncio.gather(*waiters)
        self.assertEqual(seen.index(key), 160)
        self.assertEqual([i for i in seen if i <= key], list(range(key + 1)))
        self.assertEqual(sorted(seen), list(range(key + 1 + len(waiters))))

    async def test_preview_cancellation(self):
        for text in ("hold", "hold-error"):
            self.engine.entered.clear()
            self.engine.release.clear()
            pending = asyncio.create_task(self.queue.query(text, None))
            await asyncio.wait_for(self.engine.entered.wait(), 2)
            pending.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await pending
            other = asyncio.create_task(self.queue.query("never run", None))
            await asyncio.sleep(0)
            other.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await other
            next_job = self.send("new", "fresh")
            self.assertFalse(next_job.reply.done())
            self.engine.release.set()
            self.assertEqual(await next_job.foreground(), "fresh")
            self.assertFalse(self.engine.closed)
        self.assertEqual(self.engine.calls, ["hold", "fresh", "hold-error", "fresh"])

    async def test_cancel_one_observer(self):
        job = await self.block()
        observer = asyncio.create_task(job.foreground())
        await asyncio.sleep(0)
        observer.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await observer
        self.assertEqual(job.waiting, 0)
        self.assertFalse(job.reply.done())
        self.engine.release.set()
        self.assertEqual(await job.foreground(), "hold")
        with self.assertRaisesRegex(RuntimeError, "analysis failed"):
            await self.queue.query("error", None)
        self.assertEqual(await self.queue.query("next", None), "next")

    async def test_close_and_save_disagreement_release_queued_text(self):
        docs = Documents(self.engine, lambda _event: None, lambda _doc: None)
        self.addAsyncCleanup(docs.stop)
        for name in ("closed", "disagrees"):
            item = dict(uri=name, text="original", version=1)
            docs.notify("textDocument/didOpen", dict(textDocument=item))
            doc = docs.get(name)
            job = doc.analysis
            if name == "closed":
                docs.close(name)
            else:
                with self.assertRaisesRegex(ValueError, "save differs"):
                    docs.notify("textDocument/didSave", dict(textDocument=item, text="different"))
                self.assertFalse(doc.synchronized)
            self.assertIsNone(doc.analysis)
            self.assertTrue(job.reply.done())
        await docs.queue.pump
        self.assertEqual(self.engine.calls, [])

    async def test_shutdown(self):
        active = await self.block()
        pending = self.send("pending", "queued")
        await self.queue.close()
        self.assertTrue(active.reply.cancelled() and pending.reply.cancelled())
        self.assertTrue(self.engine.closed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
