# From a changed program to a reviewable result

A maintainer has a partial record. Which inputs still fit, and do they all give the same answer? One useful outcome is a proof a recipient can audit from a file. Another is a pair of inputs that fit the record and refute the proposed guarantee. A rejected old proof alone cannot distinguish them.

## What survived

| Question | Base | Repaired caller | Information loss |
| --- | --- | --- | --- |
| [Last nibble of a selected hit](join/TASK.md) | 16 assignments, suffix 1 | A rotation preserves all four bits | 32 assignments, suffix 1 or 5 |
| [Original bank of a Rust byte literal](registry/README.md) | `42` or `4a` in hex, bank `010` | Bit reversal leaves `42` or `52`, same bank | Case folding allows `010` and `110` |

The [0.8 effort study](EFFORT.md) used the 0.7 tools. It has 12 independently reproduced decisions across two routes, two applications and three versions each. Initial answers came sooner with Entalith on this run. The median time to diagnose and check the **changes** was higher in both applications. Human performance and a recurring advantage remain open.

The [relative address](../../docs/ADDRESS.md) uses a different question about two axes of a fixed graph. In 0.9 all three applications have packet routes. The [maintenance protocol](../maintenance/PROTOCOL.md) uses separate tasks to study changes.

## Try a handoff

[Use the release packets](HANDOFF.md) to audit the three applications without issuing any evidence. The example below creates a fresh packet instead.

Use the [usual checkout](../../docs/AUDIT.md#prepare-once). For the reversal case, the Entalith author's original witness `0x4a` no longer works. The author supplied this replacement with explicit equation selections. A recipient can audit the data against the separately chosen question.

```sh
study=experiments/application
work=$(mktemp -d)
plan="$study/submissions/registry-ent-one/proof.ent"
goal="$study/registry/one/goal.json"
bin/entalith verify "$plan" --expect "$goal" --bundle "$work/reversed.vproof"
bin/entalith audit "$work/reversed.vproof" --expect "$goal" --source "$plan"
```

Now change the caller to fold case. An old packet must fail against the changed goal. To explain why there can be no corrected positive proof, test two original bytes. The study's pair checker reads only data. The fresh kernel replay then checks both positive answers and both submitted pairs against all three numeric tables.

```sh
python3 -ISB "$study/pair.py" "$study/submissions/registry-ent-two/pair.json" \
  --expect "$study/registry/two/goal.json"
python3 -ISB "$study/connect.py" --registry
```

The pair checker prints `CONFLICT 010 and 110` followed by the goal identity. For an independent check of the actual program, [rebuild the crate](registry/README.md#rebuild-and-compare). Checking a packet alone does not establish that a measurement is honest.

## Choosing the questions

The [protocol](../projects/AUTHORING.md) preceded this trial. Only the selection method and [35 SHA-256 commitments](https://github.com/yongsk0066/entalith/blob/672ee184719130c89649c96e914a35bf5e35cd21/experiments/application/COMMITMENTS.sha256) were added to the [public study branch](https://github.com/yongsk0066/entalith/tree/study/0.8-commitments) before disclosure. The coordinator verified anonymous access by 02:30:22 UTC on 2026-12-16. The first task was released at 02:42:38.707 UTC. The author had already screened candidates without seeing the tasks. Public hashes establish the inputs available for subsequent comparison. The reveal times and absence of prior access rely on the conduct of the study.

```sh
python3 -ISB experiments/application/commitments.py
python3 -ISB experiments/application/screen.py
```

This checks 33 local files and the [ranked population](population.tsv) against the [screening record](screening.json). The two external files are the compressed registry dump and the crate. The dump URL rotates. If you have the exact archived bytes, place `db-dump.tar.gz` and `syn-3.0.10.crate` in a directory named by `external`. A newer dump cannot reproduce this ordering.

```sh
python3 -ISB experiments/application/commitments.py --external "$external"
python3 -ISB experiments/application/population.py "$external/db-dump.tar.gz" \
  --expect 55f3cb67db8d51f36e45003eff339f8a82cc6f47e4786858515d2291bb2a43b3
```

The author and coordinator reproduced the same population using the published script. A separate SQL join of the pinned tables during preparation also produced the same ordering. The distribution of remaining candidates was never used to pick a different task. See [the source and API checks](registry/README.md#why-this-crate).

## What the participants received

One AI author and a separate AI recipient started in new sessions on the same Apple M2 Max. Both reported general familiarity with Rust and Lean, no known earlier use of Entalith or Qristal and no role in implementing the checker. Training data and unreported recall are unknown. Each made a separate checkout of [0.7.0](https://github.com/yongsk0066/entalith/tree/d1d3dd594c54c5cab27b43c8ef2a2e00cce81e01), checked the toolchain and ran the [status lesson](../status/README.md). Both reproduced the two successful traces, two expected refusals, five matching reports and three matching packets.

| Participant | Installation | Status lesson |
| --- | ---: | ---: |
| Author | 12 s | 136 s |
| Recipient | 7 s | 129 s |

The author recorded another nine seconds for orientation. These setup intervals include cloning the release and checking an existing toolchain. They exclude installation of the compilers on a new machine. The study ran on macOS 27.3 arm64, Python 3.15.3, Lean 4.36.0 and Rust 1.100.0. The only additions to the tested release were the [attempt recorder](attempt.py), the [direct theorem check](direct.py) and the [counterexample checker](pair.py).

The [selection](SELECTION.md) and [trial instructions](TRIAL.md) apply the [original protocol](../projects/AUTHORING.md). Each participant saw one question at a time. The author received the current code, visible tests, negative input and an independent goal. The recipient received the same question separately from the answer. Their directories were separate on one machine. This relies on compliance with the instructions.

## Compare the two routes

A successful Entalith submission includes an explicit certificate. The direct Lean submission states `Study.result` using the same library. The [comparison driver](../authoring/Compare.lean) checks the theorem at the type obtained from the independent goal. Both routes must establish existence and a common answer across all permitted inputs. Neither route may assume an extra axiom. On a disagreement the two supplied inputs are checked against the same question.

[The comparison](comparison.py) enumerates the finite input spaces using the [test oracle](../../tests/observation_oracle.py). It compares the exact goal identity, statement dependencies, axiom set, policy, toolchain and review. For a positive answer it reissues the packet and audits it in a separate workspace. On a change it retries the original source and packet and applies the old theorem at the new type. The checks of the actual programs run separately.

Inspect the fixed Lean sources before running the direct comparison. The experiment compiles the reviewed examples. A recipient of an ordinary untrusted packet can use [data-only audit](../../docs/AUDIT.md) without compiling a sender's code.

```sh
python3 -ISB experiments/application/effort.py
python3 -ISB experiments/application/report.py --check
python3 -ISB experiments/application/comparison.py
```

To reproduce the original verification under 0.7.0, copy this experiment directory into a separate clean checkout of that release and run the comparison there. Only the comparison of submitted sources needs to run on both revisions. The finite-table links first appeared in 0.8. The alternative substitution and executable filter checks use 0.9. The [upgrade job](../../.github/workflows/verification.yml) runs the older comparison at a pinned commit. The [baseline](baseline.json) and [current comparison](comparison.json) have separate review identifiers. The participant times remain observations from the original trial.

## From a finite table to the contract

[The transfer](Storage.lean) applies an ordinary explicit proof to a complete table of returned bytes. Specify the input width, a mask on the returned bits, the retained record, and the location and width of the required input field. The table can be nonlinear. The test requires that the **chosen observation** on this table has exactly the same preimage as the supplied equations. Changing the filter can require a new proof or make an affine representation impossible.

1. [Read the tables](records.py) in assignment order. Compare the byte digests with the sealed measurements. Transpose each bit position into a column whose bit `i` corresponds to input `i`. The [round-trip check](test_records.py) reconstructs every byte and challenges the order, lengths and digests.
2. [The bit-plane proof](Planes.lean) constructs the input columns. It proves that the bit for each assignment in a matrix product, affine map or filter agrees with evaluating just that assignment. This lets the kernel check one column operation across thousands of possible inputs.
3. Compare the filter column with the equations and check the requested field against the composed projection. [Translation](Translation.lean) proves that every assignment comes from an in-range row and that existence and agreement transfer **in both directions**, for every proposed answer.
4. [The replay driver](Measured.lean) rebuilds the accepted ordinary proof from source. It checks the actual and negative records, transfers both positive proofs, and proves that each submitted pair gives two matching rows with different readings. Substituting a different answer or repeating one witness fails. Changing a retained bit of the observed row breaks the connection. Changing the discarded value bit in the literal table leaves the masked question intact.

The [study drivers](drivers.py) compile a fixed list of experiment modules for each question. They collect the imports of every module in that list, including helpers such as [Reading](Reading.lean), and resolve the remaining dependencies through the [review](../../review/inputs.toml) before compilation. Inspect the experiment sources before running them. A packet cannot select executable modules.

The same transfer can now use [a relation between models](../../docs/CHANGE.md) as the positive proof after the edit. On the registry example it also applies [two executable components](registry/README.md#verify-the-consumer-of-the-measured-bytes) to the measured bits. Use the commands in [the handoff](HANDOFF.md) to select each route independently.

The [join table](join/returns.tsv) has 4,096 rows for each of three callers. The [literal table](registry/returns.tsv) has 256 rows per caller. Both use hexadecimal inputs and show bytes in return order. The kernel sees the transposed numeric data. The transpose, executable build and collection still need independent checking. The ordinary contract packet has no authority to add the transfer theorem to its own claim. The [codebook extension](../../docs/CODEBOOK.md) separately checks structural properties of every literal record.

## Follow the hit to the returned bits

The [join question](join/TASK.md) uses an actual returned payload and a downstream storage function written for this study. The two calls returned suffixes 1 and 2. The downstream storage function combines the first suffix with a four-bit mask. Its second byte initially preserves the mask. A left rotation still allows cancellation after reordering the equations. Suppressing bit 2 instead admits assignments 3729 and 3797 with the same bytes `06 03` and suffixes 1 and 5. The other route gave 1793 and 773. The experiment permits every assignment to the three incomplete nibbles, including assignments that a full QR decoder could reject.

```sh
python3 -ISB experiments/application/join/check.py
```

After [obtaining the numeric capture](../callers/README.md#send-the-numbers-to-a-reviewer) and checking its digest independently, use the same files to link the submitted guarantees to the chart.

```sh
python3 -ISB experiments/application/connect.py --replay "$work/capture" --expect "$expected"
```

The [connection](Connection.lean) uses the same 44 bytes as the chart proof. It extracts three nibbles, checks that this input satisfies the selected equations and compares its public reading to the suffix in the chart layout. The [driver](ConnectMain.lean) reconstructs the author's proof from source. A fresh kernel checks the chart, the contract and the combined proof. Changing the answer invalidates the term. The other chart fails the observation test.

For a conflict the kernel checks the two submitted witnesses, their equations and the difference between their public readings. This excludes every proposed common answer. Repeating the first witness fails. Relating all the supplied equations to Rust still depends on the finite measurements, the compiler and the collection procedure. The geometric and search assumptions of the [chart study](../callers/README.md#prove-the-selected-join) still apply.
