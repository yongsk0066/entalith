# Roadmap to 1.0

The [paused sampler](../contracts/sampling/paused.ent) has a confirmed witness and a competing byte in the queue. Can a reviewer approve a unique answer while some of that work is still pending?

**Available in [0.5.0](../CHANGELOG.md#050).** Prove that a return from a [specific Wasm program](SAMPLING.md) is in range. Explain which candidates remain possible after each scheduled event. Hand off a proof based on a complete search, a conservative summary or direct exclusion. The [previous milestone](#04--repair-a-proof-without-changing-the-claim) covers proof repairs.

**Next in [0.6](#06-to-09--test-changes-across-projects).** Measure which parts of a previous review can be reused after a change. The current reference reconstructs a paused search by replaying its events from the beginning. The 0.6–1.0 milestones are planned work.

## The release promise

An author can state a contract for an existing program, find the first missing premise, repair it and hand the result to an independent reviewer. A maintainer can change a parser, a proof or the program and find which claims need new evidence. A library author can add a domain without editing Core.

Three requirements apply throughout the plan.

- **One meaning for each claim.** The [frontend](ARCHITECTURE.md#interfaces-and-allowed-dependencies) supplies the meaning of a complete source to every client. The reviewer selects the goal and policy independently. A recovered fragment can guide an edit but cannot enter a proof.
- **An explanation tied to its inputs.** Keep the [statement, derivation and approval decision](ARCHITECTURE.md#what-can-change-independently) distinct. Link source locations to the obligations they introduce, the evidence supplied and the conclusions that depend on them. A change of exposure, executable or policy can matter even when the source is unchanged.
- **Independent replay.** The [auditor](AUDIT.md#what-a-reviewer-can-inspect) must reconstruct the complete proof from the submitted evidence and the reviewer's inputs. A reviewer can discard the editor session, suggestion engine and analysis cache.

## Critical dependencies

| Milestone | What a reviewer should be able to do | Evidence it builds on |
| --- | --- | --- |
| [0.3](#03--share-language-analysis) | Locate a missing premise and a changed execution result in two editors, then verify independently | [0.1 source locations](#01--deliver-the-independent-language) and [0.2 execution contracts](#02--prove-the-supported-execution-fragment) |
| [0.4](#04--repair-a-proof-without-changing-the-claim) | Compare repairs under a fixed goal and reject a stale suggestion | The same obligations and input identities in the CLI and both clients |
| [0.5](#05--cross-the-application-boundary) | Trace a quantitative bound and an interrupted decision to actual program state | Execution semantics, explicit assumptions and independently replayable evidence |
| [0.6–0.9](#06-to-09--test-changes-across-projects) | Test reuse, explain changed guarantees and reproduce a repair in another project | Recorded dependencies, reference replay and application cases |
| [1.0](#10--demonstrate-reuse-and-maintenance) | Reproduce three application results and assess maintenance cost | Independent authors, controlled edits and a tested compatibility policy |

Work IDs stay fixed when the schedule changes. S25–S29 cover analysis and repair. S17–S24 retain their application and release criteria. The [M numbers](ARCHITECTURE.md#proof-obligations) name mathematical obligations. [The 0.5 checks](VALIDATION.md#sampling-controls) exercise M6–M8 together.

## 0.3 — Share language analysis

The CLI and the experimental [Language Server Protocol (LSP) service](EDITOR.md#connect-another-client) share Lean analysis. The CLI remains the independent route for proof checking and audit.

**S25 complete for the current driver.** Capture one [immutable submission](AUDIT.md#identify-a-submission). Compare the entire decoded Lean request before reporting a result, including a rejection. The [execution test generator](../tests/contract_cases.py) isolates the event lists. In both orders and from separate files, `wasm-table` expects 28 and rejects the observed 29 at line 14. `wasm-actual` passes with revised observations and a different identifier. See the [0.2 report comparison](VALIDATION-030.md#compare-with-02) and [14 checkpoint controls](../experiments/execution/README.md#editing-a-trace).

**S26 complete for the three initial profiles.** The [frontend](ANALYSIS.md) exposes typed applications, evidence and open slots for `reviewed`, `affine` and `wasm`. The [plan reader](REPLAY.md) and [contract grammar](LANGUAGE.md#contract-grammar) keep separate entry points. The [differential test](VALIDATION.md#analysis-and-replay) compares complete inputs with strict elaboration. File access and editor settings stay outside Core and the proof rules.

| Public control | Required explanation |
| --- | --- |
| [Paused reader](../contracts/paused.ent#L11) | Identify the empty `join.branchB` slot and the required `Reader.Right`. Preserve the five checked steps and keep the root open |
| [Branch family](../contracts/family.ent) | Show the distinct `factor` and `observe` steps generated from the same certificate at [line 19](../contracts/family.ent#L19) |
| [Boundary trace](../contracts/neighbor.ent) | Map nine events to one `execute` proof. Change the fourth event to expect 0 after the trap in both inputs. Locate the observed 3 at [line 9](../contracts/neighbor.ent#L9) and leave the whole proof unapproved |
| [Repeated calls](../contracts/repeat.ent) | Resolve both uses of `call` to the same declaration, distinguish the two argument slots and identify the intervening frame requirement |

**S27 exercised in two clients.** [VS Code and Neovim](EDITOR.md) provide standalone syntax highlighting and use standard diagnostics, hover, definition, document symbols and completion over full-document stdio. Surviving declarations remain navigable after an incomplete edit. The clients separate advisory diagnostics, assembled steps, type checks and the kernel-checked prefix. [Client tests](../experiments/editor/README.md#how-the-clients-are-tested) cover `call` in two roles, tabs, CRLF, invalid non-ASCII input, clearing errors and navigating during replay.

**S28 exercised for local files.** [Delivery](ARCHITECTURE.md#editor-and-verifier) binds the saved input capture, document lifetime, revision, request, command and worker. Unsaved text supplies analysis only. Opening a document runs the installed analyzer. A separate explicit action invokes the CLI. Clients preserve `ACCEPTED` versus `AUDITED` and distinguish an embedded image from a local comparison. No session identity enters a proof bundle. [The proof](../experiments/editor/README.md#what-the-delivery-proof-establishes) assumes observed invalidations. File changes, host scheduling and actual client delivery require separate tests.

### 0.3 exit test

**Passed on the tested clients and fixtures.** Repeat the [two-client study](../experiments/editor/README.md). Its records separate first feedback, navigation, verification and cancellation. The [audit measurements](../experiments/authoring/README.md#audit-cost-and-limits) measure replay separately.

1. Repair the reader under `reader17`. [Coverage](../contracts/covered.ent) verifies. The [wrong exposure](../contracts/stale.ent) fails. Another process audits the packet after server shutdown. A [checksum repair](../experiments/editor/README.md#why-the-witness-matters) also preserves an independently supplied goal.
2. Verify [the boundary trace](../contracts/neighbor.ent). Replacing the image at the same path, changing 42 to 43, withdraws approval. The old digest fails. With the updated digest and unchanged expected return, `check` reports `TYPED` and verification refuses the first call at line 6.
3. Delay genuine approvals past cancellation, worker failure, close and reopen, and edit and undo. No stale approval or output packet appeared in those tests. A fresh positive control succeeded. Compare the entire reports against [clean CLI invocations](../experiments/editor/reference.py), including goals, steps, dependencies and policy.

**Open beyond the first clients.** Test semantic highlighting and richer event navigation. Consider protocol extensions only where standard features cannot express a required operation. [Human effort](RESEARCH.md#authoring-and-repair) and application-level scheduling guarantees remain separate questions.

## 0.4 — Repair a proof without changing the claim

**S29 exercised in both clients and the CLI.** S26 identifies the goal, earlier evidence and matching rules for each open premise. [Compare coverage with direct exclusion](REPAIR.md#see-both-routes) and inspect declarations, uses and retired steps together. [Generate affine certificate candidates](REPAIR.md#fix-a-certificate) on request.

The [repair boundary](ARCHITECTURE.md#repair-boundary) keeps the independent goal, policy, model and program outside the edit. Apply a confirmed change only to the matching inputs. [Verify the saved result](REPAIR.md#select-and-verify-the-edited-file) before issuing a packet. Changing a required return after a program edit starts another claim.

**Exit test passed on the [matched tasks](../experiments/repair/README.md#matched-tasks).** Compare manual repair, editor assistance and assistance with generation on a bad witness, a missing branch, a stale edit and a deliberate requirements change. Per client, 23 offers including retries yielded no incorrect suggestions. Both stale selections were rejected. Seven of nine tasks per arm recovered the original guarantee with any needed manual edits. Two required a stop. The scripts supplied 17, 6 and 0 proof lines directly and selected 0, 4 and 7 proposals respectively. Each assisted edit still needs a reviewer to inspect and confirm it. Keep the [independent human and cross-project study](RESEARCH.md#authoring-and-repair) open.

## 0.5 — Cross the application boundary

**S17–S18 passed on the calibrated pair sampler.** The [M6 proof](SEMANTICS.md#a-bound-in-eighths-of-a-code) composes input error and rounding in explicit units, including sharp and out-of-domain controls. A [separate equivalence](SEMANTICS.md#from-bytes-to-possible-worlds) connects feasibility to the return of the selected program. [Symbolic evaluation](../library/wasm/Linear.lean) covers different additions and masks implementing that sampler. [Return spacing](SEMANTICS.md#which-values-can-be-returned) makes both screens invariant under changes to endpoints that leave the allowed return codes unchanged. Floating-point execution and the physical sensor remain open.

**S19 passed for the single-lease controller.** [M8](SEMANTICS.md#the-reservation-invariant) relates each attempted transition in the executable search to a step or stutter of an inductive ledger, preserving safety. The implementation checks epoch, serial, owner and region. A cancelled ticket cannot submit later in the history. This covers serialized work. Host concurrency and fairness remain open.

**S20 passed for finite ordered populations.** [M7](SEMANTICS.md#coverage-at-a-pause) preserves the feasible cover through split, witness, prune, narrowing, cancellation, pause and resume. Every discarded region needs evidence. [Direct exclusion](../contracts/sampling/direct.ent) and both scheduled routes establish the same type. The [CLI and client comparison](../experiments/sampling/README.md#editor-and-offline-checks) traces each decision to its evidence.

**Exit test.** In the [reader](SAMPLING.md#change-the-evidence-or-the-question), A gives `00` while B remains unresolved. Full exploration establishes `00`. Early stopping also establishes it with one pending candidate. At exposure 18 an actual `11` witness establishes conflict. A different band gives inconsistency. At the original pause, a single witness already [refutes inconsistency](../contracts/sampling/refuted.ent). A coarse interval leaves a valid claim open. An old epoch fails at the offending ticket. [The measured comparison](../experiments/sampling/README.md#how-many-confirmations-are-lost) counts 42 lost confirmations with symmetric error and seven with a directional bound out of 144 true unique goals. These are observations on a fixed grid.

## 0.6 to 0.9 — Test changes across projects

Use these milestones to collect evidence for S21–S24. Keep a clean, independent replay available at every stage.

| Target | Experiment | Acceptance check |
| --- | --- | --- |
| 0.6 | Measure incremental analysis, reuse of prepared modules and [verified trace prefixes](../experiments/execution/README.md#editing-a-trace) separately | Measure [a reader that predates sampling](VALIDATION.md#fresh-verification-cost-for-the-same-contract) and the sampling pause alongside the trace. Change the epoch, bound, candidate order and one event independently. Include [distinct goals with equivalent bands](../experiments/sampling/README.md#what-if-only-the-endpoints-change). A reusable fact about their common set of returns must preserve both goal identities. Compare unchanged, changed and stale prefixes. Include checkpoint construction, validation and kernel replay in elapsed time. Disable any path that disagrees with clean replay. Retain full replay when reuse saves no time |
| 0.7 | Explain the impact of changing a definition, witness, observation, binary or policy across files | Predict affected claims before each [controlled change](ARCHITECTURE.md#what-can-change-independently). Compare predicted and actual dependencies, missed invalidations and avoidable rechecks. An old derivation may suggest a repair but carries no current approval |
| 0.8 | Have an independent author install the tools and maintain a contract in a non-QR project | Start with the [status-byte example](../experiments/status/README.md), then use a separately selected crate and a new guarantee. Record which program changes reuse a proved rule and which require new semantics. Test a [schedule repair](SAMPLING.md#ask-for-a-draft) without altering the goal or silently switching proof routes. Record setup, assistance, failures, resource use and edits without changing Core |
| 0.9 | Rehearse offline distribution, upgrades and editor compatibility | Reproduce results on a second installation. Test earlier bundles, unavailable client features, server restarts and migration failures. Publish which combinations work and which fail explicitly |

## 1.0 — Demonstrate reuse and maintenance

- **S21. Reuse.** Apply the full [change matrix](ARCHITECTURE.md#what-can-change-independently). Require agreement with independent clean replay on conclusions, assumptions and policy. Show at least one unaffected proof reused and one affected proof rejected. Measure the net cost including reconstruction. Disable unsound reuse.
- **S22. Applications.** Deliver two distinct Qristal cases tied to real callers. Candidates are a one-way persistence guarantee and an interrupted recovery decision. Document the entry point, actual return, scope and negative case for each. Deliver an independently buildable non-QR crate with different data and a user-authored contract, without QR imports or Core edits. For example, several sensor faults might produce the same public status. The existing telemetry and status-byte examples are preliminary studies.
- **S23. Effort.** Run the [matched-effort study](RESEARCH.md#matched-effort) and [authoring and repair study](RESEARCH.md#authoring-and-repair). Hold the guarantee and assumptions fixed. Compare direct Lean with Entalith. Then compare the same Entalith tasks with the CLI alone, with LSP assistance and with optional candidate generation. Publish setup and recurring costs, failures, unsupported inputs, assistance and exact trusted dependencies. Obtain independent installation and replay. Require a repeatable reduction in integration or repair work on both domains. Shorter source alone leaves the interface experimental.
- **S24. Compatibility.** Freeze the supported grammar, interpretation defaults, inference rules, diagnostics, policy profiles, bundle schema and compatibility matrix. Supply a migration or explicit rejection test for an earlier bundle. Recheck licensing and the reporting channel, then verify installation and release provenance before distribution.

**Release test.** A reviewer with the public repository, documented input revisions, approved toolchain and independent challenge can reproduce all three application results without an editor or private files. The reviewer changes one dependency, locates the precise broken obligation and checks the repaired result. Require zero false approvals in the published negative suite and successful positive controls. Passing a finite suite does not establish general soundness.

## Scope limits

The CLI and offline audit remain the reference workflow. Editor support remains experimental in 0.5. At 1.0, list a client feature as stable only where the two-client tests, stale-result controls, compatibility checks and independent repair study support that claim. Keep unqualified features experimental. Editor adoption cannot satisfy a missing application proof or waive S21–S24.

Native instructions, unrestricted Rust or LLVM refinement, general IEEE arithmetic, whole-camera correctness and distributed liveness remain outside the first stable scope. A missing release condition stays open until satisfied or explicitly revised in a [reviewed decision](DECISIONS.md).

## Evidence through 0.2

The records below preserve the original work IDs and the limits of each result. Use the [validation record](VALIDATION.md) for the current control counts.

### 0.0.1 — Reconstruct one decision

- **S01 complete.** Fixed the [review inputs](../review/inputs.toml), models, allowed axioms and [expected roots](../review/challenges.toml) separately from candidate plans. Checked a hand-written Lean baseline and a direct exclusion baseline against the same exposure 17 goal.
- **S02 complete.** Isolated [Core](CORE.md) implements M1, M2 and the scope rules of M4. Replayed the [original Qristal theorems](QRISTAL.md#theorem-reuse-in-001) via a nontrivial graph transfer and a geometry cover. The [restricted plan reader](LANGUAGE.md#plan-grammar) accepts only a reviewer-selected set of closed rules.
- **S03 complete.** Recorded two [disassembly inventories](../experiments/wasm/inspection.json), compared the field product against Rust MIR and proved a conditional correspondence between mathematical lookup representations. Chose the product export as the first execution target.

**Exit test passed locally.** A covered split closes. Deleting B leaves a checked prefix. Both a right summary and an exclusion proof repair it. Another graph, an altered helper and a retained axiom fail for distinct reasons. An empty plan stays open. The [original replay suite](VALIDATION-001.md#failure-controls) checks these outcomes and inspects actual rule dependencies. No QR-specific definition enters Core.

### 0.0.5 — Relate a real target

The [lookup models](../review/Layout.lean) supply bounds and conditional agreement. The new proof decodes a fixed executable, reads its 768 table bytes and connects each permitted invocation to carryless multiplication and long division. The polynomial, instructions and prestate have separate negative controls. Core is unchanged.

- **S04 complete.** [The product contract](TARGET.md) links the locked module to an independent polynomial result for all i32 arguments narrowed to bytes, with a realizable prestate. The reusable execution fragment followed in [0.2](#02--prove-the-supported-execution-fragment).
- **S05 complete.** Proved M3 for all three [binary witnesses](SEMANTICS.md#binary-certificates). The [net-flow checker](../adapters/qristal/FlowCertificate.lean) reaches the same graph goal. Physical realization and the concrete accumulator remain open.
- **S06 complete.** [Typed imports](LANGUAGE.md#reviewed-specializations) resolve closed parameters against independent laws. Changed helpers, wrong substitutions and hidden dependencies fail.
- **S07 complete.** Tested [hax to Lean, hax to F* and Anneal](SOURCE.md) on one source assertion. Compared [direct Lean, reconstructed plans, Why3 and Loom](COMPARISON.md#one-bounded-computation) on one bounded state change, including the false claim that no error occurs. With the tested versions and settings, these trials supplied no external proof eligible for [strict replay](RESEARCH.md#backend-adoption). They did not compare equal authoring effort.
- **S08 complete.** [Finite publication safety](SEMANTICS.md#publication-safety) checks two jobs, their actual reported bytes and coverage of every feasible word at issuance. It covers all finite traces with one possible epoch advance. Separate counterexamples refute weaker checks and unconditional progress.

**Exit test passed locally.** The [0.0.5 suite](VALIDATION-005.md) checks the product, rejects altered bytes and proves why an edited table breaks the result. It certifies all three binary outcomes and checks the finite invariant with an actual issuance. The implementation result applies only to the wrapper in its stated model. The source, host runtime, concrete scheduler and production QR caller remain outside the claim.

### 0.1 — Deliver the independent language

The [recovery contract](../contracts/recovery.ent) states the equations and witness from the [original unique-output fixture](../review/Affine.lean) and adds a second branch with a different observation map. The [direct reference](../proofs/Observation.lean) proves the first claim equivalent to the original. The [interrupted reader](../contracts/paused.ent) and [Wasm contract](../contracts/product.ent) use the same reconstruction path.

- **S09 implemented.** The [restricted Lean-hosted parser](LANGUAGE.md#contract-grammar) preserves line and column spans. Controls reject host syntax, duplicate names, incomplete interpretations and width changes.
- **S10 implemented.** Typed rules construct contract, import, certificate, observation and composition judgments. [Branch families](LANGUAGE.md#combine-branches) expand to individual proof steps against an independently decoded goal. A branch can establish the answer or [prove impossibility](LANGUAGE.md#account-for-an-impossible-branch). No registration edit is needed for new binary data. Adding a new kind of judgment still requires a library proof, data decoder and term builder in Lean.
- **S11 implemented.** [Check, verify, explain and audit](AUDIT.md) separate typing from proof. The offline auditor reconstructs the submitted derivation in a preinstalled approved environment with no solver, search or package installation.
- **S12 exercised.** [Recovery and telemetry](../experiments/authoring/README.md) are two models of the same affine profile. Both take new inputs as source and goal data. The [13 examples, 55 syntax and typing cases and 36 semantic changes](VALIDATION-010.md#contract-controls) exceed the initial 20 and 10 control thresholds. The first edit comparison records additional work and missed answers as well as successes. Replay includes the real 903-byte product. A separate [CRC32 experiment](../experiments/checksum/README.md) proves a flag recoverable from seven selected checksum bits and exhibits a failure with the lowest fifteen. Independent human authoring time and usability remain unmeasured.

**Engineering exit test.** From a clean checkout, locate the missing branch, supply the reviewed law, reject stale evidence and reject a forged approval. Report the affected conclusion and source location. These operations require no edits to the foundational library. [Reproduction steps](VALIDATION.md#repeat-the-checks) cover the positive and negative cases. The proofs establish results about the declared model. Physical realization and broader maintenance savings remain open.

**Authoring result.** A branch family reduced [repeated proof edits](../experiments/authoring/README.md#follow-up-controls). Adding a branch still required at least as many proof-region edits as direct Lean. The [repair study](RESEARCH.md#authoring-and-repair) keeps the explicit form as a control and asks whether the saving extends to recurring work on an independently built program.

### 0.2 — Prove the supported execution fragment

- **S13 complete for the specified fragment.** [Decoder correspondence and stack checking](TARGET.md#supported-binary-grammar) relate packed bytes to a list grammar and inductive typing. Unsupported images fail verification. [Finite engine comparisons](../experiments/execution/README.md#binary-comparison) test the human mapping to Wasm.
- **S14 complete for the fragment.** [M5 and M9](ARCHITECTURE.md#proof-obligations) separate cost from the unbudgeted result and compose calls through a checked frame. [Exact joins](../experiments/execution/README.md#branch-joins) preserve arbitrary postconditions and apply to a four-path Wasm example. On a separate integer fixture direct expansion is still competitive for short paths.
- **S15 complete for two compiled wrappers.** The [accumulator](MEASUREMENTS.md#stateful-accumulation) shares the product block and adds a visible load, XOR and store. The caller, compiler and 66-function graph probe need separate work.
- **S16 exercised.** [Fourteen comparisons](../experiments/execution/README.md#editing-a-trace) change bytes, build, ABI or state and compare eligible prefixes, stale prefixes and fresh replay. The [unregistered example](LANGUAGE.md#write-an-execution-trace) needs only bytes and two data files. Changing the order of two operations in a [standalone Rust crate](../experiments/status/README.md) breaks the old trace even after selecting the new file. The counter covers event transitions only. S21 still needs evidence of net time savings including checkpoint creation, validation and proof reconstruction.

**Exit test passed within this scope.** [Both repeated-call derivations](TARGET.md#two-calls) use the same decoder, validator and generic rules. A second call is unconditional only within the frame. A table edit can invalidate the universal reasoning even when a [finite trace](../contracts/session.ent) proves a specific changed result after revising its events.

### Initial work

| ID | Evidence so far | Next acceptance check |
| --- | --- | --- |
| A01 | Standalone repository, [isolated Core](CORE.md) and dual [Apache-2.0](../LICENSE-APACHE) / [MIT](../LICENSE-MIT) licensing | Check distribution names and review Reservoir indexing before the first package release |
| A02 | [Default and full upstream checks](MEASUREMENTS.md#upstream-checks) reproduced | Refresh on each revision change |
| A03 | [Nine claims](QRISTAL.md#claims-and-missing-evidence) mapped. Two mathematical applications and two compiled field wrappers replayed | Bind real caller and result identities |
| A04 | Typed claims, validity, realization and sound binary and net-flow checkers | Connect one checker to a caller's concrete data |
| A05 | General entailment, restriction, discharge, transfer, closed specialization and [one execution interface](TARGET.md#two-calls) | Exercise an application-level postcondition |
| A06 | Pinned cases, typed bindings, transitive axiom checks and [verified prefix reuse](../experiments/execution/README.md#editing-a-trace) | Extend comparison to changed definitions and policies |
| A07 | Graph call path recorded and net flow linked to mathematical balance | Relate the actual accumulator and budgeted calls to those definitions |
| A08 | [MIR and Wasm](MEASUREMENTS.md#two-views-of-the-lookup), [Rust tools](SOURCE.md) and [Why3 and Loom](COMPARISON.md) | Identify an execution boundary for an actual caller |
| A09 | [Plan and kernel controls](VALIDATION.md#failure-controls), changed ABI, traps, frame edits and [joins](../experiments/execution/README.md#branch-joins) | Challenge reuse across a change of interpretation |
| A10 | Fresh kernel checks, upstream replay and offline bundles | Independent installation and cross-host replay |
