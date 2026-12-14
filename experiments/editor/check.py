"""Replay the delivery model and compare it with the ledger used by the server."""
from copy import copy
from dataclasses import replace
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from replay import call
from server.lifetime import Context, Ledger, Ticket

BASE = Context("document", 1, 1, 1, "request", "verify", "bytes")
START = [None, BASE, replace(BASE, version=2), replace(BASE, command="check"),
         replace(BASE, command="audit")]
STATUS = [None, "ACCEPTED", "AUDITED", "TYPED", "REJECTED"]


def transition(state, event):
    after = copy(state)
    if event == 0:
        after.invalidate()
    elif event < len(START):
        after.begin(START[event])
    else:
        ticket = state.ticket or Ticket(state.serial, BASE)
        seen = ticket.context
        if event == 6:
            ticket, seen = Ticket(1, BASE), BASE
        elif event == 7:
            seen = replace(seen, inputs="other")
        elif event == 11:
            seen = replace(seen, opened=2)
        outcome = {8: "AUDITED", 9: "TYPED", 10: "REJECTED"}.get(event, "ACCEPTED")
        after.deliver(ticket, seen, {"mode": seen.command, "status": outcome, "code": int(event == 10),
                                     "approved": outcome in ("ACCEPTED", "AUDITED")})
    return after


def codes(state, depth):
    context = START.index(state.ticket.context if state.ticket else None)
    status = STATUS.index(state.report["status"] if state.report else None)
    yield state.serial * 100 + context * 10 + status
    if depth:
        for event in range(12):
            yield from codes(transition(state, event), depth - 1)


def check(data):
    *claims, values = data.decode().splitlines()
    for name, line in zip(("noRevival", "scope", "changed", "oneShot", "delivers"), claims, strict=True):
        allowed = "[propext, Quot.sound]" if name in ("noRevival", "scope") else "[propext]"
        if line != f"'Entalith.Delivery.{name}' depends on axioms: {allowed}":
            raise ValueError(f"unexpected axiom set for {name}")
    actual = list(codes(Ledger(), 4))
    for i, (a, b) in enumerate(zip(actual, map(int, values.split()), strict=True)):
        if a != b:
            raise ValueError(f"delivery state {i} differs, Python {a}, Lean {b}")
    print(f"Delivery ledger matches Lean on {len(actual)-1} transitions across {12**4} histories")


def main():
    with tempfile.TemporaryDirectory(prefix="delivery-") as tmp:
        env = dict(os.environ, LEAN_PATH=tmp)
        dest = Path(tmp) / "experiments/editor/Delivery.olean"
        dest.parent.mkdir(parents=True)
        lean = ["lean", "-DautoImplicit=false", "-DwarningAsError=true"]
        call([*lean, "-o", dest, "experiments/editor/Delivery.lean"], ROOT, env)
        call(["leanchecker", "--verbose", "--fresh", "experiments.editor.Delivery"],
             ROOT, env, timeout=480)
        check(call([*lean, "--run", "experiments/editor/Compare.lean"], ROOT, env))


if __name__ == "__main__":
    main()
