# Compare the same edit with a clean replay

The [change matrix](../../docs/ARCHITECTURE.md#what-can-change-independently)
distinguishes thirteen ways a previously checked result can stop
applying. This trial compares restoring **compiled imports** with
rebuilding from reviewed source. The recipient still reconstructs the
proof from the question and evidence. No row uses an earlier verdict.

## Run the comparison

Use the [pinned installation](../../docs/AUDIT.md#prepare-once), the
[preparation inventory](../../review/preparation.sha256) and a trusted
checkout on Linux or macOS. No adjacent repository is required.

```sh
study=experiments/handoff
work=$(mktemp -d)
shasum -a 256 -c review/preparation.sha256
python3 -ISB "$study/matrix_report.py"
python3 -ISBu "$study/replay_matrix.py" "$work/fresh.jsonl"
python3 -ISB "$study/matrix_report.py" "$work/fresh.jsonl"
```

[The runner](replay_matrix.py) gives the same explicit inputs to the
source and prepared launchers. It compares exit status, approval,
the entire canonical response and every issued byte. That includes
ordered steps, policy, transitive assumptions, refusal details and
work counters. An unexpected approval, missing refusal, divergent
report or file after failure stops the comparison. Every successful
issue without proposals has a fresh audit. Two project reissues with
proposals must produce identical bytes to the separately audited files.
The verifier reads the previous packet only as a source of candidate
calculations on those reissues and on one failing project.

## Controls and edits

The [inputs](edits.py) and [expected outcomes](matrix_report.py) are
separate. The counts are paired commands. Each pair runs on both
paths. One edit can require rejection of an older packet, a fresh
submission, and independent receipt.

| Row | Pairs | Change and required result |
| --- | ---: | --- |
| Controls | 12 | Establish five base proofs and check their packets. Also read the embedded image without an external file for both executable profiles |
| 1 | 3 | Reorder equations with a repeated row. Match the new occurrences and reject the old packet |
| 2 | 5 | Add an independent constraint. Check both a current certificate and a map into the wider model |
| 3 | 11 | Remove a constraint, reverse a literal or erase a bit. Prove a current answer, a preservation relation or an explicit conflict as selected |
| 4 | 7 | Swap the input columns and the reader, or recode a literal. Verify the map on the selected models |
| 5 | 7 | Change positions in a single source and a project. Reissue against the new bytes, also with proposals |
| 6 | 8 | Choose another equal occurrence, then the wrong one. Replace an imported proof body under a different review |
| 7 | 12 | Refuse an unauthorized module before reading it. Replace or remove a provider step. Change an epoch diagnostic in a separate installation and check its new failure text |
| 8 | 5 | Swap the executable, choose an unsupported ABI or change a memory byte. Distinguish refusal from malformed input |
| 9 | 3 | Change a symmetric screen with two pending candidates to a directed one. The first proof remains open, the second closes |
| 10 | 5 | Replace six credits with seven or three. Charge the cancellation in both |
| 11 | 3 | Increment the epoch with the same recorded data. Require new evidence for that exposure |
| 12 | 2 | Remove `propext` from the allowed axioms. Refuse the previous packet and the reconstructed dependency closure |
| 13 | 4 | Refuse malformed project or proposal bytes and a future schema. After an unavailable Lean prefix, check the original packet with the valid toolchain |

The last row includes a separate missing-installation probe on each
path. Rows 6, 7 and 12 each also try to open the earlier installation
under the changed review. These five environment checks require
refusal before a result can be used. They have no comparable canonical
proof reply and are outside the table. Modified sources live in
disposable test installations with separate review identities. See
also the [different interpretation under an unchanged name](../../docs/REUSE.md#six-records-with-different-lifetimes)
and the [migration controls](../../docs/COMPATIBILITY.md).

### Vary the reviewed code

For the proof-body, diagnostic and axiom controls the runner first
stages an isolated copy. It changes one reviewed file, updates that
file's checksum in the temporary review and selects the new review
digest in the temporary preparation inventory. The three launcher
checksums remain fixed. Each variant must refuse the old installation
and the previous receipt. The [host tests](../../tests/test_preparation.py)
also change the launcher or its inventory alone and require refusal
before a build.

## Read the results

The [record](matrix.jsonl) includes four setups and 87 pairs of
commands. Each path has 26 successful issues, 27 successful audits,
27 rejections including 20 stale packets, six invalid requests and
one open proof. [The scorer](matrix_report.py) binds every old packet
to its original issue and every receipt to its new evidence. It compares
the response digests against a fresh run without imposing time or
machine-specific build thresholds. The runner checks the complete
responses before reducing them to digests.

After a provider edit, `Pulse.tick` supplied a reusable calculation.
Removing the required proof still made the project invalid. After
a line moved, `Board.reading` and `Pulse.tick` could both supply
calculations. In all three cases, the results outside `work` matched
the separate runs without proposals. A first harness attempt compared
the shape of `work` with proposals on one side only. It stopped at the
first provider edit. The retained run checks both sides with identical
flags, then checks the effect of enabling proposals separately.

An additional probe found a disagreement outside the first 84 pairs.
An unauthorized name gave `INVALID` during prepared discovery, losing
the selection and manifest bindings from the source verifier's `REJECTED`.
Both had refused approval. The prepared path now uses the reviewed
project reader for discovery, compares its input with the frozen copy
and preserves partial input bindings. The retained comparison adds
that probe and malformed manifest and recipe inputs. The [refusal tests](../../tests/test_preparation.py)
also check a missing project source.

A later probe found that missing single inputs and occupied destinations
could lose the review or question digest in the prepared refusal. If both
the question and source were bad, the host could report the second error
first. The corrected host completes each stage in source verification
order. Thirteen additional acquisition and destination controls compare
the full structured errors. Two incompatible flag combinations are
command-line errors on both paths. These cases are outside the 87 pairs.

Before any decoding of a proof packet, the two paths also run a
[comparison of input order](../../tests/test_preparation.py). It
crosses three current questions, six choices for the earlier question
or image and nine assignments of source and packet files. All nine
complete reads returned the same question and raw bytes. All 153
incomplete reads agreed on the first error and retained digests.
Reading a file does not establish its validity. The source path can
follow final symbolic links on individual claims. That case is outside
the [prepared input policy](../../docs/PREPARATION.md).

The [project prediction study](../../docs/PROJECTS.md#predict-an-edit)
counts missed and excess visits against complete replay. This matrix
measures a different boundary. All required proofs are reconstructed
and **zero modules are exempt from proof checking**. Exact agreement
on these cases cannot prove general equivalence. Machine time here
includes other activity, fixed command order and three artificial
rebuilds. Use the [balanced handoff comparison](RESULTS.md) to assess
setup cost and repeated decisions.
