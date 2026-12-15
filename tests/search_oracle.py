"""Reachability oracle for the small second instance in Transactions.lean."""
from __future__ import annotations

from dataclasses import dataclass, replace
import itertools
import json


@dataclass(frozen=True)
class State:
    issued: int = 0
    lease: tuple | None = None
    paused: bool = False
    finished: int = 0
    cancelled: int = 0
    queue: tuple = ((1, 2, 3),)
    seen: tuple = ()

    def snapshot(self):
        pending = [x for group in self.queue for x in group]
        if sorted(x for x in (*self.seen, *pending) if x != 3) != [1, 2] or 3 in self.seen:
            raise AssertionError("lost a feasible world or fabricated a witness")
        if self.issued != self.finished + self.cancelled + int(self.lease is not None):
            raise AssertionError("miscounted reservation")
        return [3-self.issued, ticket(self.lease) if self.lease else None, self.paused, self.finished,
                self.cancelled, list(map(list, self.queue)), list(self.seen)]


def ticket(fields):
    return dict(zip(("epoch", "serial", "owner", "subject"), fields, strict=True))


def commands():
    for epoch in (17, 18):
        yield {"pause": {"epoch": epoch}}
        yield {"resume": {"epoch": epoch}}
    for fields in itertools.product((17, 18), range(1, 5), (6, 7), (1, 2, 3)):
        arg = {"ticket": ticket(fields)}
        yield {"take": arg}
        yield {"cancel": arg}
        for work in ("prune", *({"split": {"count": n}} for n in range(4)),
                     *({"witness": {"value": n}} for n in (1, 2, 3, 4)),
                     *({"narrow": {"retained": ids}}
                       for ids in ([], [1], [2], [1, 2], [2, 1], [1, 1], [3]))):
            yield {"submit": dict(arg, work=work)}


def advance(s: State, event: dict) -> State | None:
    op, arg = next(iter(event.items()))
    if op in ("pause", "resume"):
        if arg["epoch"] == 17 and s.lease is None and s.paused != (op == "pause"):
            return replace(s, paused=not s.paused)
        return None
    t = tuple(arg["ticket"].values())
    epoch, number, _, head = t
    if op == "take":
        if (epoch == 17 and s.lease is None and s.queue and head == s.queue[0][0]
                and not s.paused and s.issued < 3 and number == s.issued + 1):
            return replace(s, lease=t, issued=number)
        return None
    if s.lease != t:
        return None
    if op == "cancel":
        return replace(s, lease=None, cancelled=s.cancelled+1)
    xs, *rest = s.queue
    work = arg["work"]
    seen = s.seen
    if work == "prune":
        if set(xs) & {1, 2}:
            return None
    elif "witness" in work:
        value = work["witness"]["value"]
        if (value,) != xs or value not in (1, 2):
            return None
        seen = (value, *seen)
    elif "split" in work:
        k = work["split"]["count"]
        if not 0 < k < len(xs):
            return None
        rest[:0] = [xs[:k], xs[k:]]
    else:
        remain = tuple(x for x in xs if x in (1, 2))
        if work["narrow"]["retained"] != list(remain):
            return None
        if remain:
            rest.insert(0, remain)
    return replace(s, lease=None, queue=tuple(rest), finished=s.finished+1, seen=seen)


def check(execute):
    events = list(commands())
    histories = {State(): []}
    states = list(histories)
    matrix = []
    accepted = 0
    for s in states:
        next_states = []
        for i, e in enumerate(events):
            nxt = advance(s, e)
            if nxt is not None:
                accepted += 1
                if nxt not in histories:
                    states.append(nxt)
                    histories[nxt] = histories[s] + [i]
            next_states.append(nxt.snapshot() if nxt else None)
        matrix.append([s.snapshot(), next_states])
    grid = {"commands": events, "paths": list(histories.values())}
    raw = execute(grid)
    for i, (line, row) in enumerate(zip(raw.splitlines(), matrix, strict=True)):
        # Compare typed JSON. Python equality would identify False with 0.
        want = json.dumps(row, sort_keys=True)
        actual = json.dumps(json.loads(line), sort_keys=True)
        if actual != want:
            raise AssertionError(f"transaction differs in state {i}")
    total = len(matrix)*len(events)
    return len(matrix), len(events), accepted, total-accepted


def decisions(execute):
    # Place each world outside the upper bound, in the gap or in the
    # lower bound. Two pairs share outputs. Byte 3 is never realized.
    grid, expected = [], []
    completions = 0
    for flags in itertools.product(range(3), repeat=5):
        seen = [i for i, mark in enumerate(flags) if mark == 2]
        pending = [i for i, mark in enumerate(flags) if mark == 1]
        grid.append(dict(seen=seen, pending=pending))
        answers = set()
        for subset in itertools.product((False, True), repeat=len(pending)):
            world = seen + list(itertools.compress(pending, subset))
            values = {i // 2 for i in world}
            answer = next(iter(values)) if len(values) == 1 else "conflict" if values else "empty"
            answers.add(answer)
            completions += 1
        expected.append([[answers == {a}, a in answers, answers == {a} or a not in answers]
                         for a in ("empty", "conflict", 0, 1, 2, 3)])
    for i, (line, want) in enumerate(zip(execute(grid).splitlines(), expected, strict=True)):
        if json.dumps(json.loads(line)) != json.dumps(want):
            raise AssertionError(f"incorrect decision for {grid[i]}")
    return len(grid), len(grid)*6, completions
