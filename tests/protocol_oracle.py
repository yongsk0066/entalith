"""Compare every Lean transition, then compute reachability without an invariant."""
from collections import deque
from itertools import product

EPOCHS = (17, 18)
ANSWERS = (0x00, 0x11)
SLOTS = (None, *product(EPOCHS, ANSWERS))
STATES = list(product(EPOCHS, SLOTS, SLOTS, ("running", "paused", "issued")))
INDEX = {state: i for i, state in enumerate(STATES)}
EVENTS = (*product(EPOCHS, ("left", "right"), ANSWERS),
          "pause", "resume", "issue", "advance", "idle")
START = (17, None, None, "running")
REPORTS = {17: {"left": 0, "right": 0}, 18: {"left": 0, "right": 0x11}}


def transition(state, event):
    epoch, left, right, phase = state
    if event == "advance" and epoch == 17:
        return 18, None, None, "running"
    if phase == "paused" and event == "resume":
        phase = "running"
    elif phase == "running":
        if event == "pause":
            phase = "paused"
        elif event == "issue" and left and right and left[1] == right[1]:
            phase = "issued"
        elif isinstance(event, tuple):
            t, job, value = event
            if t == epoch and value == REPORTS[epoch][job]:
                if job == "left":
                    left = t, value
                else:
                    right = t, value
    return epoch, left, right, phase


def check(output: str) -> None:
    rows = [list(map(int, line.split())) for line in output.splitlines()]
    allowed = set()
    for i, (state, row) in enumerate(zip(STATES, rows, strict=True)):
        epoch, left, right, phase = state
        current = (left in (None, (epoch, REPORTS[epoch]["left"])) and
                   right in (None, (epoch, REPORTS[epoch]["right"])))
        safe = current and (phase != "issued" or epoch == 17 and left == right == (17, 0))
        expected = [INDEX[transition(state, event)] for event in EVENTS]
        number, initial, invariant, permission, *edges = row
        if (number, initial, permission, edges) != (i, state == START, safe, expected):
            raise AssertionError((state, row, expected))
        if invariant:
            allowed.add(state)

    reached, queue = {START}, deque([START])
    while queue:
        state = queue.popleft()
        for event in EVENTS:
            target = transition(state, event)
            if target not in reached:
                reached.add(target)
                queue.append(target)

    issued = {state for state in reached if state[-1] == "issued"}
    if reached != allowed or len(reached) != 17 or issued != {(17, (17, 0), (17, 0), "issued")}:
        raise AssertionError((reached ^ allowed, issued))
    print(f"protocol: {len(STATES)} states, {len(EVENTS)} events, "
          f"{len(STATES) * len(EVENTS)} transitions, {len(reached)} reachable, {len(issued)} issued")
