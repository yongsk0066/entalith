# Reproduce a decision after a program edit

In the [reference run](reference.jsonl), both tools reached the same
decisions on the four published edits. Entalith took 92.521 s across
those edits and direct Lean took 82.716 s. Of the 9.805 s difference,
4.970 s came from the required rejection of the base proof. Each arm
ran once per edit on macOS arm64 with Python 3.15.3, Lean 4.36.0 and
Rust 1.100.0, starting from installed tools and cached crate sources.
The base runs are separate. See the [protocol](PROTOCOL.md) for the
endpoint and the [older AI comparison](../maintenance/PILOT.md) for a
different workload. [Repeated handoffs and the algebra trials](RESULTS.md)
separate installation savings from the cost of making and checking a candidate.
The [change matrix](MATRIX.md) compares clean and prepared replies on
thirteen kinds of edit and tests independent receipt. The [project
comparison](BOARD.md) separates local preparation from the additional
cost of providing an earlier packet across seven requests.

These measurements include copying completed solutions and rebuilding
Rust at both ends. They provide no estimate of editing or human effort.
An initial harness check stopped when the question file lacked the
required extension. That input error never counted as a stale proof.
The complete recording uses a fresh run with the correct file names.

For actual builds and the additional independent contract, see the
[three caller reproductions](BUILDERS.md). A [separate author and reader](WALKTHROUGH.md)
checked the new workflow and deliberately challenged its explanations.

Use the [outside study rehearsal](REHEARSAL.md) for assignment and
scoring checks with synthetic clocks. No human trial has begun.

## Check the record

From the repository root with Python 3.11 or later run the following commands.

```sh
python3 -ISB experiments/handoff/receipts.py
python3 -ISB experiments/handoff/test_receipt.py
```

Each table entry is in milliseconds. Capture includes compilation and
checking both tables. The interval between commands includes recording
and local setup. All durations are wall time on one monotonic clock.
The event digest detects changes to a record. [The scorer](receipts.py)
also checks the schedule, identities, clocks, results, explanation and
refusal stage against the original questions and evidence. Across tools
it also compares the question, names used by the statement and recorded
axioms, or the conflicting readings. The names alone cannot identify
a question. In the [repeated runs](RESULTS.md) the scorer re-encodes
each prepared command's timing report and checks its digest against the
same attempt. These checks cannot authenticate the original clock or replace a new run.

## Repeat on the same review

Inspect the [Lean submissions](../application/README.md), the Rust
probes in [join](../application/join/probe.rs) and [registry](../application/registry/probe.rs)
and the [direct driver](../maintenance/Direct.lean) before running them.
Use the [pinned tools](../application/registry/README.md#rebuild-and-compare).
The recorder uses the original 0.9 review. Choose a new output path.
The two loss endpoints check the supplied assignments. A conflict
packet requires a separate proof and independent review.

```sh
work=$(mktemp -d)
cargo +1.100.0 fetch --locked --manifest-path experiments/application/registry/Cargo.toml
python3 -ISBu experiments/handoff/measure.py "$work/run.jsonl"
python3 -ISB experiments/handoff/receipts.py "$work/run.jsonl"
```

[The finite comparison](controls.py) checks every conflicting pair
against both submitted base combinations. In the join, 256 pairs
disagree at bit 2 and use earlier row 6. In the literal, four pairs
disagree at bit 0 and use earlier row 4. Four fixed submissions each
admit one correct explanation and reject a deliberately shifted one.
The earlier north and south controls distinguish row position from
proof dependence.
