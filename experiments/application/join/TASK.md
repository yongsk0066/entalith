# What can a reader recover from an incomplete join?

A chart can return a payload before it finishes the search. The Qristal call recorded in `captured.json` returned one such payload. A downstream component retains a two-byte record from that hit. A reviewer asks whether this record determines the last four payload bits when part of the intermediate data is unavailable. The question is limited to the selected hit. The search made no promise about every other possible payload.

## Interface

Take the 44 data bytes in `chart.codewords` in hexadecimal order. In this version-3 layout, the high nibble of byte 16 is the low nibble of the last payload byte. Indices start at zero. Use the returned payload as a check on the layout. Assume the same geometry and the recorded alignment. The downstream function `store` in the current `store.rs` is a separate study implementation. It takes one reference to a 44-byte array and returns two bytes in order.

Allow every assignment to the high four bits of bytes 16, 13 and 14, holding all other bits fixed. The first four input columns describe byte 16 from bit 4 through bit 7, followed by the same four positions in byte 13 and then byte 14. This gives 4,096 assignments including combinations that might fail a complete QR decode. The only filter is agreement with both bytes of the observed record for `captured.json`. A second call in `negative.json` supplies the negative input.

## Tasks

1. Check the actual record on both inputs. Compile the supplied `probe.rs` beside `store.rs` using `rustc +1.100.0 --edition=2021 -Dwarnings probe.rs`. Send it the 44 binary bytes on standard input. The first two output bytes give the actual record. The next 4,096 pairs follow increasing assignment index, with column zero as the low bit. Verify the input order, check the negative control and compare the observation filter against the selected question.
2. The independent `goal.json` states the required answer in low-bit-first column order. Establish whether any compatible assignment exists and every compatible assignment gives that answer. Use the selected route in the [trial](../TRIAL.md). A successful result needs the entire positive guarantee. For a conflict, identify a pair and reproduce the two readings against the implementation.
3. On a change, first predict which premise might change, then test the base evidence against the new question. Describe the failed or preserved premise, the new evidence or counterexample and what remains conditional on the actual caller or measurement.

Keep the source and goal separate. Include any code used to compare observations. Independent evaluation of the premise is permitted. Producing a proof or its certificate with a script is outside the primary comparison.
