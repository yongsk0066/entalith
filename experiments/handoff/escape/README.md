# Can the archive still identify an escaped byte's group?

Inspect a literal such as `b'\xD6'`. All seven token bytes are
occupied. Drop just the low bit of the last hex digit. On this
writer only `D6` and `D7` match. They share high bits 5, 6 and 7
in that order, so [the contract](Digit.ent) recovers group 6
(`011`). [Recovering the entire byte](exact.json) fails on that
[same pair](exact-conflict.json).

When the writer reverses the input bits first, the archive still
matches exactly the same tokens. The **original** inputs are now
`6B` and `EB`, in groups 3 and 7. [The counterexample](reverse-conflict.json)
checks both. Reading slot 0 would incorrectly give group 6 twice.
The constructor received the reversed byte. The archive has no
permission to read that slot.

| Selected bytes | Hex, in slot order |
| --- | --- |
| Mask on slots 1 through 7 | `ff ff ff ff ff fe ff` |
| Observed masked token | `62 27 5c 78 44 36 27` |
| Group field of the original input | `e0` |

The independent builder supplied the observation questions for [the group](bank.json), [the octet](exact.json)
and [the reversed input](reverse.json),
evidence, [two encoders and three consumers](codebook/author/project.json)
and [receiver's selection](codebook/reviewer/roots.json).
The individual packets and the project packet have a separate
[digest inventory](SHA256SUMS). They are development cases.

## Rebuild and challenge

Set up the [locked Rust, Wasm and Node tools](../../application/registry/README.md#rebuild-and-compare)
and [approved Lean installation](../../../docs/AUDIT.md#prepare-once).
Run from the repository root. Use a new output directory.

```sh
work=$(mktemp -d)
registry=experiments/application/registry
cargo +1.100.0 fetch --locked --manifest-path "$registry/Cargo.toml"
python3 -ISBu "$registry/check.py" --emit "$work/tables"
python3 -ISBu experiments/handoff/escape.py "$work/tables" --exchange
```

[This check](../escape.py) compares all 256 records of each selected
table against both the archive and the independent question. For each
of three questions [the caller](../escape.mjs) passes the seven token
bytes as two little-endian words to the existing `retain` and `equal`
Wasm components. Both comparisons must succeed.
[The Lean link](../Token.lean) proves equality of the composed
selection and the codebook predicate for every pair of component
memories. It connects that selection to the affine observation
and the reading of the original input. [Three instantiated proofs](../TokenMain.lean)
passed fresh kernel replay with 2,775 declarations and only
`propext` and `Quot.sound`. Changing the reading offset to 1
invalidated each application.

Change byte 1,718 (input 214, slot 6) in both the supplied records
and the questions. Changing `36` to `37` modifies the omitted bit
and preserves the selected inputs. Changing it to `34` leaves
only `D7`. In both cases the original encoder fails to reproduce
the table. Its consumers lose the export, while the reverse path
survives. The five module codes are `1 1 1 0 0`. Keep the bytes and
claim group 6 for the original inputs after reversal instead.
Only the final consumer fails, giving `0 0 0 0 1`.

The [collection and compilation assumptions](../BUILDERS.md) still
apply. These component proofs start with a supplied table and word
layout. The larger Syn executable exceeds the supported image size.
