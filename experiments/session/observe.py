"""Record the real queue through its submission, withdrawal and dispatch interfaces."""
from __future__ import annotations

import asyncio
from functools import partial
from itertools import permutations
import json
import sys

from workload import ROOT, require

sys.path.insert(0, str(ROOT))
from server.scheduler import AnalysisQueue


async def record(initial, order=(), *, traffic=False, limit=None):
    queue = AnalysisQueue(None)
    if limit is not None:
        queue.overtakes = limit
    events, waiters = [], []
    watched = initial[-1]

    def note(op, key):
        events.append(dict(op=op, key=key, pending=list(queue.pending)))

    def submit(k):
        job = queue.submit(k, partial(run, k))
        note("submit", k)
        return job

    async def run(k):
        note("serve", k)
        if traffic and watched in queue.pending and (k == 1 or k > watched):
            if k == 1:
                submit(999)
                queue.drop(999)
                note("drop", 999)
            require(len(waiters) < 200, "watched key starved")
            job = submit(watched + len(waiters) + 1)
            submit(watched)
            waiters.append(asyncio.create_task(job.foreground()))
            await asyncio.sleep(0)

    # Establish a zero streak and hold the active call until every waiter is ready.
    release = asyncio.Event()
    queue.submit(0, release.wait)
    await asyncio.sleep(0)
    batch = {k: queue.submit(k, partial(run, k)) for k in initial}
    start = list(queue.pending)
    require(start == initial, "initial order")
    waiters.extend(asyncio.create_task(batch[k].foreground()) for k in order)
    await asyncio.sleep(0)
    release.set()
    await queue.pump
    await asyncio.gather(*waiters)
    for job in batch.values():
        job.reply.result()
    return dict(initial=start, events=events)


async def histories():
    rows = []
    for n in range(1, 7):
        keys = list(range(1, n+1))
        for size in range(n+1):
            for order in permutations(keys, size):
                rows.append(await record(keys, order))
    rows.append(await record(list(range(1, 34)), traffic=True))

    # Invalid controls include a real run of a queue allowing a fifth promotion.
    extra = await record(list(range(1, 7)), range(2, 7), limit=5)
    require([e["key"] for e in extra["events"]] == [2, 3, 4, 5, 6, 1], "fifth promotion")
    wrong = await record([1, 2, 3])
    wrong["events"][0]["pending"].reverse()
    withdrawn = await record([1])
    withdrawn["events"][:0] = [dict(op="drop", key=1, pending=[]), dict(op="submit", key=1, pending=[1])]
    unfinished = await record([1, 2])
    unfinished["events"].pop()
    return rows, [extra, wrong, withdrawn, unfinished]


def check_service(ws, study):
    rows, controls = asyncio.run(histories())
    path = ws.work / "calls.jsonl"
    with path.open("x") as out:
        for row in rows + controls:
            print(json.dumps(row), file=out)
    replies = list(map(json.loads, study(ws, "Observe", path.name).splitlines()))
    require(len(rows) == 2372 and len(replies) == len(rows) + len(controls), "missing trace")
    require(replies[len(rows):] == [None] * len(controls), "invalid trace accepted")
    for row, counts in zip(rows, replies[:len(rows)], strict=True):
        served = [e["key"] for e in row["events"] if e["op"] == "serve"]
        require(counts == [served.index(k) for k in row["initial"]], "different service counts")
    require(replies[len(rows)-1][-1] == 160, "missing worst case")
    print("Queue replay", len(rows), "histories,", sum(len(r["initial"]) for r in rows),
          "initial keys, 160 turns reached,", len(controls), "invalid histories refused")
