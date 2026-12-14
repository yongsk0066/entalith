# Roadmap to 1.0

**0.0.1 implemented and checked locally.** The [validation record](VALIDATION.md) covers S01–S03. [Replay an interrupted proof](REPLAY.md) or [build the library](CORE.md) from source. The next milestone is 0.0.5. A real execution contract, a user-authored declaration language and independent release qualification remain open.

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

S identifiers are stable work references. Follow the dependencies below. The plan grammar (S09), sensor model (S22) and measured proof dependencies (S23) are early probes. Their completion criteria stay at the later milestones. The [M numbers](ARCHITECTURE.md#proof-obligations) name mathematical obligations, independently of release versions.

## Initial work

| ID | Evidence so far | Next acceptance check |
| --- | --- | --- |
| A01 | Standalone repository, [isolated Core](CORE.md) and dual [Apache-2.0](../LICENSE-APACHE) / [MIT](../LICENSE-MIT) licensing | Check distribution names and review Reservoir indexing before the first package release |
| A02 | [Default and full upstream checks](MEASUREMENTS.md#upstream-checks) reproduced | Refresh on each revision change |
| A03 | [Nine claims](QRISTAL.md#claims-and-missing-evidence) mapped. Two mathematical applications replayed | Bind implementation and result identities |
| A04 | Typed claims, validity, realization and typed checker interface | Supply actual checker-specific proofs |
| A05 | General entailment, restriction, discharge and relational transfer | Specialize imported laws without handwritten linking code |
| A06 | [Pinned cases](REPLAY.md#inspect-other-challenges), reachable definitions and transitive axiom checks | Compare typed instantiations and changed helpers |
| A07 | Graph call path recorded and net flow linked to mathematical balance | Relate the actual accumulator and budgeted calls to those definitions |
| A08 | [MIR and Wasm](MEASUREMENTS.md#two-views-of-the-lookup) plus [Why3 and Loom controls](COMPARISON.md) | Compare source tools under pinned conditions and justify the decoder |
| A09 | [Plan, identity, dependency and kernel controls](VALIDATION.md#failure-controls) | Mutate real execution inputs and interpretation choices |
| A10 | Local fresh kernel checks and scripted upstream replay | Independent installation and offline bundle audit |

## 0.0.1 — Reconstruct one decision

- **S01 complete.** Fixed the [review inputs](../review/inputs.toml), models, allowed axioms and [expected roots](../review/challenges.toml) separately from candidate plans. Checked a hand-written Lean baseline and a direct exclusion baseline against the same exposure 17 goal.
- **S02 complete.** Isolated [Core](CORE.md) implements M1, M2 and the scope rules of M4. Replayed the [original Qristal theorems](QRISTAL.md#theorem-reuse-in-001) via a nontrivial graph transfer and a geometry cover. The [restricted plan reader](LANGUAGE.md#plan-grammar) accepts only a reviewer-selected set of closed rules.
- **S03 complete.** Recorded two [disassembly inventories](../experiments/wasm/inspection.json), compared the field product against Rust MIR and proved a conditional correspondence between mathematical lookup representations. Chose the product export as the first execution target.

**Exit test passed locally.** A covered split closes. Deleting B leaves a checked prefix. Both a right summary and an exclusion proof repair it. Another graph, an altered helper and a retained axiom fail for distinct reasons. An empty plan stays open. The [replay suite](VALIDATION.md#failure-controls) checks these outcomes and inspects actual rule dependencies. No QR-specific definition enters Core.

## 0.0.5 — Relate a real target

Start from the existing [lookup models](../review/Layout.lean). First bind the exact 768 table bytes and prove that the array result equals the chosen carryless polynomial specification for every byte pair, independently of the MIR transcription. Then relate that function to the actual selected target, including conversions, effects and failure behavior. The layout theorem can supply address bounds and conditional table agreement. It cannot supply either remaining proof. Require a wrong polynomial and a changed table to break the appropriate obligation. Keep machine semantics and binary checkers in libraries outside Core.

- **S04.** Prove a contract for the locked field product or a justified smaller real target. Include the relation between its representation and the mathematical result. A verified source refinement may serve here with a recorded decision. Keep the Wasm requirement at 0.2.
- **S05.** Prove M3 for all three [binary witnesses](SEMANTICS.md#binary-certificates). Reuse the proved mathematical net-flow link on the graph side. Keep any remaining gap to the concrete accumulator explicit. Check column order, inconsistent systems and two feasible answers. Do not infer physical realizability from relaxed equations.
- **S06.** Resolve typed imports against independent declarations, instantiate their laws and finish M4. Reject a changed helper with unchanged public spelling.
- **S07.** Attempt hax Lean, hax F* and Anneal on the same contract. Record unsupported features and remaining assumptions. Compare a Why3 translation and a Loom local rule on one common bounded computation. Document any blocker and keep only routes that meet the [adoption test](RESEARCH.md#backend-adoption). No adapter is mandatory.
- **S08.** Replay initial containment, successor closure and safety for one finite protocol. Refuse to widen the job count or infer liveness.

**Exit test.** Require an actual checked target, a rejected bad representation or prestate, a successful binary witness of each kind and a replayed finite invariant. A wrapper supports a claim about that wrapper only. Logs and exhaustive tests cannot replace a target proof. Narrow the target if blocked and publish the excluded behavior.

## 0.1 — Deliver the independent language

- **S09.** Extend the experimental plan grammar to a restricted Lean-hosted declaration surface. Preserve spans, reject command injection, ambiguous conversions and missing interpretations. Move to a separate parser if the host cannot enforce the boundary.
- **S10.** Generate typed goals for contracts, imports, certificates, bridges and composition. Instantiate an existing rule without handwritten linking code. Compare the result to the independent challenge.
- **S11.** Provide `check`, `verify`, `explain` and `audit`. Package a selected derivation with explicit assumptions. Replay offline in a preinstalled approved environment with search and solver processes disabled.
- **S12.** Have a user write a contract, supply a witness and compose two facts without editing Lean. Replay the real target. Include at least 20 conformance cases and 10 semantic mutations with expected reasons. Measure the [first edit sequence](RESEARCH.md#authoring-and-repair) now.

**Exit test.** From a fresh checkout, diagnose the missing branch, repair it and reject a stale observation and a forged success. Show the source location and affected conclusion. If the repair requires editing foundational lemmas, fix library interfaces before adding new syntax.

## 0.2 — Prove the supported execution fragment

- **S13.** Define supported sections, validation, ABI, instruction semantics, instantiation, host assumptions, effects and permitted prestates. Reject unsupported bytes before approval.
- **S14.** Prove M5 and M9 through a checked evaluator or a sound local VC generator. Separate normal return, trap, divergence and evaluator exhaustion. Exercise a state join and compare against direct expansion on the [branch family](COMPARISON.md#measured-generation-cost).
- **S15.** Apply the fragment to an actual compiled module. If S04 proved the product, require a second contract exercising a different operation or effect. Record the gap to the production caller.
- **S16.** Replay independently after changes to bytes, build identity, ABI and table state. Compare incremental and clean decisions.

**Exit test.** Reconstruct the contract from exact bytes through invocation. Demonstrate one valid repeat call and one changed prestate that cannot reuse approval. Keep the supported subset small. An unproved decoder or an implicit reliance on the host blocks this milestone.

## 0.5 — Cross the application boundary

- **S17–S18.** Prove M6 with explicit domains, units and rounding for a bounded sampler or projection. Test a boundary input and a failed domain premise. Label any remaining gap to floating-point code.
- **S19.** Establish M8 for one actual scheduling transition, including identity, ownership, cancellation and accounting. A trace or an abstract finite model alone is insufficient.
- **S20.** Establish M7 across splitting, pruning, pausing and resuming a finite search. Combine feasible witnesses and summaries with the real transition. Require evidence for every discarded region. Replay the competing direct exclusion derivation on the same model.

**Exit test.** Show a completed answer, a justifiably early answer with work pending, a real conflict, inconsistency and a genuinely unresolved case. Refuse a stale epoch. Report how many valid confirmations are lost through approximation. Do not infer camera coverage or elapsed-time guarantees.

## 1.0 — Demonstrate reuse and maintenance

- **S21.** Apply every [controlled change](ARCHITECTURE.md#what-can-change-independently). Require agreement with independent clean replay on conclusions, assumptions and policy. Show at least one unaffected proof reused and one affected proof rejected. Disable unsound reuse.
- **S22.** Deliver two distinct Qristal cases tied to real callers. Candidates are a one-way persistence guarantee and an interrupted recovery decision. Document the entry point, actual return, scope and negative case for each. Add an independently buildable non-QR crate with different data and a user-authored contract. A suggested case is several sensor fault explanations producing the same public status. No QR imports or Core edits for this case.
- **S23.** Publish the [comparison protocol and results](RESEARCH.md), including failures, unsupported inputs, total authoring and repair work, and exact trusted dependencies. Obtain an independent installation and replay. Demonstrate a repeatable reduction in integration or repair work on both domains with equivalent guarantees. If the only saving is shorter surface text, keep the interface experimental.
- **S24.** Freeze the supported grammar, interpretation defaults, inference rules, diagnostics, policy profiles, bundle schema and compatibility matrix. Supply a migration or explicit rejection test for an earlier bundle. Recheck licensing and the reporting channel, then verify installation and release provenance before distribution.

**Release test.** A reviewer with the public repository, documented input revisions, approved toolchain and independent challenge can reproduce the three application results without private files. The reviewer changes one dependency, sees the precise broken obligation and checks the repaired result. Require zero false approvals in the published negative suite and successful positive controls. A finite qualification suite does not establish general soundness.

## Scope limits

Native instructions, unrestricted Rust or LLVM refinement, general IEEE arithmetic, whole-camera correctness, distributed liveness and editor integrations are outside the first stable scope. An experiment can proceed early. A missing release condition remains visible until satisfied or explicitly revised in a reviewed decision.
