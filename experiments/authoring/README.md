# What changed when we added a branch?

**Measured on two small models.** Adding a branch took four proof-region line edits in direct Lean, eight in an explicit recovery contract and seven in a telemetry contract. [Branch expansion](../../contracts/family.ent) brought the contract costs down to five and four. Both languages required two edits to renew the two certificates after a change of epoch. This study establishes feasibility. It gives no evidence of a general reduction in author time.

The practical difference is the review boundary. A new binary model and its proof can arrive as data, with a reviewer-selected goal. The reviewer can see the affected branch and independently reconstruct the proof without loading a contributor's Lean file. All proofs here still rely on Lean and on the chosen interpretation.

## Repeat the experiment

Use the [installed toolchain](../../docs/AUDIT.md#prepare-once) and run from the repository root.

```sh
python3 experiments/authoring/run.py
python3 experiments/authoring/timing.py
```

The [runner](run.py) recomputes the deterministic [results](results.json) and fails on any difference. Use `--output` with a new local path to examine changed results. The [timing script](timing.py) reports independent wall times. No private input, QR checkout or external prover is needed.

## Protocol

The primary metric is the number of hand-authored proof-region lines changed from the named parent in each [paired edit](fixtures.py). A proof region starts with the first Lean theorem or the first contract certificate or claim. Ignore blank lines, whole-line comments and the closing Lean namespace. Count a contiguous replacement as the larger of the removed and added line counts. Include witnesses, evidence rows and proof wiring. Count changes to model declarations separately in the whole-file metric. Include formatting in the byte total. The same independent JSON or named challenge serves both routes, so its preparation cost is common.

The [reader](Reader.lean), [recovery](Recovery.lean) and [telemetry](Telemetry.lean) files are direct proofs written for this comparison. The corresponding [contracts](../../docs/LANGUAGE.md) use the same library laws. A fixed script produces variants of those hand-authored files. For a positive case a [comparison harness](Compare.lean) submits the compiled direct theorem at the **same independently specified type** as the contract, through the same kernel replay and policy. The script compares the full statement dependency sets and axioms. For a failure it checks the expected type mismatch. The [finite oracle](../../tests/observation_oracle.py) enumerates the binary models directly. A bad witness can fail while the requested conclusion remains true.

## First results

Each pair in the table gives direct Lean first, explicit Entalith second. The starting rows count all lines entered. The parent for each change is in [the raw data](results.json). Exact byte counts, diagnostics, checked prefix length, both proof closures and goal identities are retained there.

| Edit | Proof lines changed | Whole file lines changed | Outcome |
| --- | ---: | ---: | --- |
| Start with a missing B | 2 / 7 | 6 / 10 | Lean still expects `Right`. Entalith locates the missing argument with five checked steps |
| Repair B by coverage | 1 / 2 | 1 / 2 | Both establish `Reader.GlobalBytes` |
| Repair by excluding a rival | 1 / 6 | 1 / 6 | Same statement and axioms |
| Supply a different exposure | 1 / 2 | 1 / 2 | Both refuse the later summary |
| Recovery, one branch | 4 / 9 | 11 / 20 | Both accept |
| Recovery, add a second branch | 4 / 8 | 6 / 16 | Both accept |
| Telemetry, one board | 4 / 9 | 11 / 19 | Both accept |
| Telemetry, add a second board | 4 / 7 | 6 / 12 | Both accept |
| In either model, change only the expected epoch | 0 / 0 | 0 / 0 | Previous root rejected |
| Update the declared epoch only | 0 / 0 | 1 / 1 | Stale witnesses rejected |
| Renew both witnesses | 2 / 2 | 2 / 2 | Both accept |
| Swap the eastern decoder rows | 0 / 0 | 1 / 2 | Same observed output on the sole feasible eastern word |
| Change one offset, then undo it | 0 / 0 each | 1 / 1 each | Both refuse the changed answer, then accept the repair |
| Change the western witness | 1 / 1 each | 1 / 1 each | `101` fails, `011` succeeds |
| Change indentation | 1 / 6 | 1 / 18 | Both accept, illustrating sensitivity of the metric to layout |

Across the 20 pairs there were 12 jointly verified results and eight unproved submissions. Each of the eight parent bundles tested against a different independent goal was refused, including the equivalent-on-domain decoder change. These are separate counts. The changed decoder with a bad offset yields two different public answers. Refusing the other submissions does not by itself establish a false goal.

The recovery statement reaches 1,497 declarations. Direct Lean at the two-branch goal reaches 1,600 declarations in total, including ten study definitions and theorems. The reconstructed derivation reaches 1,590. A smaller count alone says little about effort. Setup includes the shared observation laws, two independent input readers, the term builder, the evidence format, and the study fixtures. Review the [code inventory](../../docs/ARCHITECTURE.md#repository-layout) and [change history](../../CHANGELOG.md). The comparison harness, variant generator, proposed-certificate generator and timing scripts are additional code outside both per-edit totals.

## Follow-up controls

After the explicit comparison we introduced `agree over branches`. For both models the [controls](controls.py) compare all checked judgments, theorem names, dependencies and axioms between explicit and expanded forms. Adding a second branch required only its data and certificate. The proof region changed by 5 lines in recovery and 4 in telemetry. The full-file changes were 13 and 9 lines. The resulting two-branch sources occupied 706 and 589 bytes respectively. Direct Lean used 746 bytes in each case. This is a follow-up on the same fixtures. Independent transfer remains open.

Two isolated review copies change an unrelated theorem or rewrite a used proof tactic. The old lock rejects the changed source. A new test lock rejects the previous receipt. Reverification at the new lock succeeds with the same statement, allowed axioms and closure sizes of 141 and 1,590 respectively. This conservative strategy spends work on unrelated changes. [Image controls](../../docs/VALIDATION.md#contract-controls) separately change the bytes of a reviewed execution target.

## Suggest a certificate

The optional [whole-file producer](propose.py) shares [binary row reduction](../../repair/producer.py) with the [proof editor](../../docs/REPAIR.md). It uses elimination to find a feasible input and express each composed output row as a combination of equations. When a row reduces to $0=1$, it retains the combination for a contradiction certificate. It requires a feasible branch before printing a candidate file. It has no authority to approve it. In particular, failure to find a certificate is a producer result. The auditor never invokes this script.

```sh
work=$(mktemp -d)
python3 -I experiments/authoring/propose.py goals/recovery.json > "$work/suggested.ent"
bin/entalith explain "$work/suggested.ent" --expect goals/recovery.json
bin/entalith verify "$work/suggested.ent" --expect goals/recovery.json --bundle "$work/result.vproof"
bin/entalith audit "$work/result.vproof" --expect goals/recovery.json
```

Generated two-branch candidates are 586 bytes for recovery and 488 bytes for telemetry. The control suite verifies those files, one-branch variants and two boundary cases. These automatic outputs are excluded from the manual proof-edit comparison. The producer returned a candidate for exactly the 44 true goals in the 128 one-bit combinations. The [separate two-route test](../../docs/VALIDATION.md#contract-controls) checks actual proofs and refusals for all 128.

### Impossible alternatives

One branch could be inconsistent even when the other was sufficient to establish a public answer. Requiring a feasible input for both missed the [gate example](../../contracts/gate.ent). The [revised join](../../docs/SEMANTICS.md#public-observations) separates proof of impossibility from evidence for a value.

Across [128 paired one-bit models](../../tests/observation_oracle.py), the checker agreed with enumeration on 24 true and 104 false proposals. Sixteen of the true goals have exactly one feasible branch. All eight empty unions failed. The producer supplied a separate candidate for each of the 24 true goals and each verified. Both approaches retain the independent requirement for at least one feasible input.

### Generated branch combinations

The [enumerator](../../tests/observation_oracle.py) also builds 32 fixed-seed models with one to four branches, two to six input bits and two output bits. Of 1,704 assignments across 80 branches, 441 satisfy their equations. The projection has multiple possible values in 44 branches. The first output cancels a shared linear term. The second uses another row combination. We set the two offsets to obtain a known answer and enumerate again to check it.

The [runner](controls.py) checked all 32 generated proofs. For each, we flipped one bit in a row combination. We then took the original proof and flipped an observation offset in **both** the contract and the independent goal, keeping the proposed answer fixed. All 64 variants failed at the expected mathematical checks. These 96 replays are separate from the 20 edit pairs and the one-bit enumeration. The generated models exercise mixed widths and nonunique intermediate values. They do not sample arbitrary programs.

## Audit cost and limits

The [timing sample](timing.json) records five paired trials on Apple Silicon using Python 3.15.3 and the pinned Lean installation. The 81,346-byte recovery bundle took a median of 10.774 seconds to recheck with an empty build directory and 1.041 seconds using the immediately preceding build in the same workspace. Each trial reads the packet, launches a new Lean process for proof replay, checks in a fresh kernel and compares all bytes. The timer excludes toolchain discovery, initial review loading and first issuance. OS caches were left alone and other test processes ran on the same host. The ordinary audit starts from source. For successive verification requests, see the separate [session study](../session/README.md#successive-reviews).

The [reproduction test](../../tests/test_language.py) checks the review digest, regenerated bundle bytes by SHA-256, size and medians. These are machine timings from one host. The implementer prepared both sets of fixtures. The line counts include layout changes and omit the cost of converting masks to numbers. No human author time, matched training budget or independent human reproduction was measured. The examples share an affine library. Telemetry is a small model, with no buildable external crate or hardware validation. The [1.0 study](../../docs/RESEARCH.md#matched-effort) still needs independent applications, measured recurring work, a second implementation boundary and a transfer test on fresh users.
