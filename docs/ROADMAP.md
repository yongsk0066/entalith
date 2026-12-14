# Roadmap to 1.0

**[0.1.0 development version](../CHANGELOG.md#unreleased).** The [first record](VALIDATION-001.md) covers S01–S03 and the [0.0.5 record](VALIDATION-005.md) covers S04–S08. The [current checks](VALIDATION.md) cover S09–S12. [Write a contract](LANGUAGE.md), [repair an interrupted proof](../README.md#try-a-repair) or [audit it offline](AUDIT.md). The next implementation milestone is a reusable execution fragment. Independent human trials and distribution qualification remain open.

## The release promise

A developer working in an existing project writes a contract in `.ent`, combines reviewed evidence, sees exactly why a conclusion remains open, repairs the missing link and hands an independent reviewer a replayable result. After changing a parser or implementation, the developer can see precisely which evidence still applies. A library author can support another domain without editing Core.

Carry one reader example through every milestone. An interrupted reader has a witness for bytes 00 under A and an unresolved B. Show the open premise, then close it with a covering summary. Replace B with a feasible 11 and demonstrate ambiguity. Change the exposure and reject the old proof. In parallel use the [field product](ARCHITECTURE.md#first-artifact-contract) to test whether the same rule interface reaches real execution. Never claim that verifying multiplication proves recovery.

## Critical dependencies

| Milestone | Deliverable a reviewer can inspect | Entry requirement |
| --- | --- | --- |
| 0.0.1 | Independent Core, a real theorem import, one replayed derivation and one rejected edit | Reviewed statements and fixed upstream inputs |
| 0.0.5 | Real target proof, three binary certificate rules and a finite safety result | Core reconstruction and independent challenge |
| 0.1 | User-authored language example, explainable failure and offline audit | Checked target and reusable rule signatures |
| 0.2 | Reusable Wasm fragment with end-to-end decoding and invocation | Stable obligations and executable semantics |
| 0.5 | Concrete scheduling transition, quantitative result and interrupted search | Replayable user workflow and verified execution fragment |
| 1.0 | Two real Qristal applications, independent crate, stable language and audited bundles | Comparable authoring results, change tests and independent reproduction |

S identifiers are stable work references. Follow the dependencies below. The telemetry fixture is an early probe for S22, and the paired edits are an initial measurement for S23. Neither replaces the later applications or independent study. The [M numbers](ARCHITECTURE.md#proof-obligations) name mathematical obligations, independently of release versions.

## Initial work

| ID | Evidence so far | Next acceptance check |
| --- | --- | --- |
| A01 | Standalone repository, [isolated Core](CORE.md) and dual [Apache-2.0](../LICENSE-APACHE) / [MIT](../LICENSE-MIT) licensing | Check distribution names and review Reservoir indexing before the first package release |
| A02 | [Default and full upstream checks](MEASUREMENTS.md#upstream-checks) reproduced | Refresh on each revision change |
| A03 | [Nine claims](QRISTAL.md#claims-and-missing-evidence) mapped. Two mathematical applications and one compiled wrapper replayed | Bind caller and result identities |
| A04 | Typed claims, validity, realization and sound binary and net-flow checkers | Connect one checker to a caller's concrete data |
| A05 | General entailment, restriction, discharge, transfer and closed specialization | Apply data-dependent specialization to a second execution target |
| A06 | [Pinned cases](REPLAY.md#inspect-other-challenges), typed bindings, changed helpers and transitive axiom checks | Compare dependency-aware reuse with clean replay |
| A07 | Graph call path recorded and net flow linked to mathematical balance | Relate the actual accumulator and budgeted calls to those definitions |
| A08 | [MIR and Wasm](MEASUREMENTS.md#two-views-of-the-lookup), [Rust tools](SOURCE.md) and [Why3 and Loom](COMPARISON.md) | Test the execution fragment on a second target |
| A09 | [Plan, identity, byte, interpretation and kernel controls](VALIDATION.md#failure-controls) | Extend the contract controls to a changed ABI and state join |
| A10 | Fresh kernel checks, upstream replay and offline bundles | Independent installation and cross-host replay |

## 0.0.1 — Reconstruct one decision

- **S01 complete.** Fixed the [review inputs](../review/inputs.toml), models, allowed axioms and [expected roots](../review/challenges.toml) separately from candidate plans. Checked a hand-written Lean baseline and a direct exclusion baseline against the same exposure 17 goal.
- **S02 complete.** Isolated [Core](CORE.md) implements M1, M2 and the scope rules of M4. Replayed the [original Qristal theorems](QRISTAL.md#theorem-reuse-in-001) via a nontrivial graph transfer and a geometry cover. The [restricted plan reader](LANGUAGE.md#plan-grammar) accepts only a reviewer-selected set of closed rules.
- **S03 complete.** Recorded two [disassembly inventories](../experiments/wasm/inspection.json), compared the field product against Rust MIR and proved a conditional correspondence between mathematical lookup representations. Chose the product export as the first execution target.

**Exit test passed locally.** A covered split closes. Deleting B leaves a checked prefix. Both a right summary and an exclusion proof repair it. Another graph, an altered helper and a retained axiom fail for distinct reasons. An empty plan stays open. The [original replay suite](VALIDATION-001.md#failure-controls) checks these outcomes and inspects actual rule dependencies. No QR-specific definition enters Core.

## 0.0.5 — Relate a real target

The [lookup models](../review/Layout.lean) supply bounds and conditional agreement. The new proof decodes a fixed executable, reads its 768 table bytes and connects each permitted invocation to carryless multiplication and long division. The polynomial, instructions and prestate have separate negative controls. Core is unchanged.

- **S04 complete.** [The product contract](TARGET.md) links the locked module to an independent polynomial result for all i32 arguments narrowed to bytes, with a realizable prestate. Keep the reusable Wasm requirement at 0.2.
- **S05 complete.** Proved M3 for all three [binary witnesses](SEMANTICS.md#binary-certificates). The [net-flow checker](../adapters/qristal/FlowCertificate.lean) reaches the same graph goal. Physical realization and the concrete accumulator remain open.
- **S06 complete.** [Typed imports](LANGUAGE.md#reviewed-specializations) resolve closed parameters against independent laws. Changed helpers, wrong substitutions and hidden dependencies fail.
- **S07 complete.** Tested [hax to Lean, hax to F* and Anneal](SOURCE.md) on one source assertion. Compared [direct Lean, reconstructed plans, Why3 and Loom](COMPARISON.md#one-bounded-computation) on one bounded state change, including the false claim that no error occurs. With the tested versions and settings, these trials supplied no external proof eligible for [strict replay](RESEARCH.md#backend-adoption). They did not compare equal authoring effort.
- **S08 complete.** [Finite publication safety](SEMANTICS.md#publication-safety) checks two jobs, their actual reported bytes and coverage of every feasible word at issuance. It covers all finite traces with one possible epoch advance. Separate counterexamples refute weaker checks and unconditional progress.

**Exit test passed locally.** The [0.0.5 suite](VALIDATION-005.md) checks the product, rejects altered bytes and proves why an edited table breaks the result. It certifies all three binary outcomes and checks the finite invariant with an actual issuance. The implementation result applies only to the wrapper in its stated model. The source, host runtime, concrete scheduler and production QR caller remain outside the claim.

## 0.1 — Deliver the independent language

The [recovery contract](../contracts/recovery.ent) states the equations and witness from the [original unique-output fixture](../review/Affine.lean) and adds a second branch with a different observation map. The [direct reference](../proofs/Observation.lean) proves the first claim equivalent to the original. The [interrupted reader](../contracts/paused.ent) and [Wasm contract](../contracts/product.ent) use the same reconstruction path.

- **S09 implemented.** The [restricted Lean-hosted parser](LANGUAGE.md#contract-grammar) preserves line and column spans. Controls reject host syntax, duplicate names, incomplete interpretations and width changes.
- **S10 implemented.** Typed rules construct contract, import, certificate, observation and composition judgments. [Branch families](LANGUAGE.md#combine-branches) expand to individual proof steps against an independently decoded goal. A branch can establish the answer or [prove impossibility](LANGUAGE.md#account-for-an-impossible-branch). No registration edit is needed for new binary data. Adding a new kind of judgment still requires a library proof, data decoder and term builder in Lean.
- **S11 implemented.** [Check, verify, explain and audit](AUDIT.md) separate typing from proof. The offline auditor reconstructs the submitted derivation in a preinstalled approved environment with no solver, search or package installation.
- **S12 exercised.** [Recovery and telemetry](../experiments/authoring/README.md) are two models of the same affine profile. Both take new inputs as source and goal data. The [13 examples, 55 syntax and typing cases and 36 semantic changes](VALIDATION.md#contract-controls) exceed the initial 20 and 10 control thresholds. The first edit comparison records additional work and missed answers as well as successes. Replay includes the real 903-byte product. A separate [CRC32 experiment](../experiments/checksum/README.md) proves a flag recoverable from seven selected checksum bits and exhibits a failure with the lowest fifteen. Independent human authoring time and usability remain unmeasured.

**Engineering exit test.** From a clean checkout, locate the missing branch, supply the reviewed law, reject stale evidence and reject a forged approval. Report the affected conclusion and source location. These operations require no edits to the foundational library. [Reproduction steps](VALIDATION.md#repeat-the-checks) cover the positive and negative cases. The proofs establish results about the declared model. Physical realization and broader maintenance savings remain open.

**Next design constraint.** A branch family reduced repetitive wiring, but adding a branch still required as many or more proof-region edits as direct Lean. Keep the explicit form as a control. Before stabilizing the grammar, test whether reusable rule declarations reduce recurring work on an independently built program, including artifact changes and failing proofs.

## 0.2 — Prove the supported execution fragment

- **S13.** Generalize the [single-module shape](TARGET.md) to a specified fragment. Prove correspondence for decoding and stack validation across the fragment. Define the ABI, effects, host assumptions and permitted prestates. Reject unsupported bytes before approval.
- **S14.** Prove M5 and M9 through a checked evaluator or a sound local VC generator. [Compose two calls](ARCHITECTURE.md#composing-state-changes) with an intervening memory change. Separate normal return, trap, divergence and evaluator exhaustion. Exercise a state join and compare against direct expansion on the [branch family](COMPARISON.md#measured-generation-cost).
- **S15.** Apply the fragment to a second compiled module with an operation or effect beyond the S04 product export. Record the gap to the production caller.
- **S16.** Replay independently after changes to bytes, build identity, ABI and table state. Compare incremental and clean decisions.

**Exit test.** Use the same proved decoder, validator and invocation rules on both compiled modules. Exercise a second call and reject evidence carried across a prestate change that breaks the contract. Keep the supported subset small. An unproved decoder or an implicit reliance on the host blocks this milestone.

## 0.5 — Cross the application boundary

- **S17–S18.** Prove M6 with explicit domains, units and rounding for a bounded sampler or projection. Test a boundary input and a failed domain premise. Label any remaining gap to floating-point code.
- **S19.** Establish M8 for one actual scheduling transition, including identity, ownership, cancellation and accounting. A trace or an abstract finite model alone is insufficient.
- **S20.** Establish M7 across splitting, pruning, pausing and resuming a finite search. Combine feasible witnesses and summaries with the real transition. Require evidence for every discarded region. Replay the competing direct exclusion derivation on the same model.

**Exit test.** Show a completed answer, a justifiably early answer with work pending, a real conflict, inconsistency and a genuinely unresolved case. Refuse a stale epoch. Report how many valid confirmations are lost through approximation. Do not infer camera coverage or elapsed-time guarantees.

## 1.0 — Demonstrate reuse and maintenance

- **S21.** Apply every [controlled change](ARCHITECTURE.md#what-can-change-independently). Require agreement with independent clean replay on conclusions, assumptions and policy. Show at least one unaffected proof reused and one affected proof rejected. Disable unsound reuse.
- **S22.** Deliver two distinct Qristal cases tied to real callers. Candidates are a one-way persistence guarantee and an interrupted recovery decision. Document the entry point, actual return, scope and negative case for each. Add an independently buildable non-QR crate with different data and a user-authored contract. A suggested case is several sensor fault explanations producing the same public status. No QR imports or Core edits for this case.
- **S23.** Run the [matched-effort study](RESEARCH.md#matched-effort) across the selected routes. Publish the [comparison protocol and results](RESEARCH.md), including failures, unsupported inputs, total authoring and repair work, and exact trusted dependencies. Obtain an independent installation and replay. Demonstrate a repeatable reduction in integration or repair work on both domains with equivalent guarantees. If the only saving is shorter surface text, keep the interface experimental.
- **S24.** Freeze the supported grammar, interpretation defaults, inference rules, diagnostics, policy profiles, bundle schema and compatibility matrix. Supply a migration or explicit rejection test for an earlier bundle. Recheck licensing and the reporting channel, then verify installation and release provenance before distribution.

**Release test.** A reviewer with the public repository, documented input revisions, approved toolchain and independent challenge can reproduce the three application results without private files. The reviewer changes one dependency, sees the precise broken obligation and checks the repaired result. Require zero false approvals in the published negative suite and successful positive controls. A finite qualification suite does not establish general soundness.

## Scope limits

Native instructions, unrestricted Rust or LLVM refinement, general IEEE arithmetic, whole-camera correctness, distributed liveness and editor integrations are outside the first stable scope. An experiment can proceed early. A missing release condition remains visible until satisfied or explicitly revised in a reviewed decision.
