# Roadmap to 1.0

The first five steps in [a reader proof](../contracts/paused.ent) pass, but `join` still needs evidence for branch B. Where should the author supply it? Now change a [Wasm program](LANGUAGE.md#write-an-execution-trace) without touching its contract. Which observation fails first?

**Available in [0.2.0](../CHANGELOG.md#020).** The CLI can [explain the missing branch](../README.md#try-a-repair), [verify a finite execution](LANGUAGE.md#write-an-execution-trace) and [replay a bundle offline](AUDIT.md#hand-off-a-proof). See the [current checks](VALIDATION.md) and [earlier milestones](#evidence-through-02).

**Next in [0.3](#03--share-language-analysis).** Answer both questions while editing. Build a common analysis service for the CLI and an experimental language server using the Language Server Protocol (LSP). The CLI must still verify and audit a submission on its own. All milestones from 0.3 onward are planned work.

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

Work IDs stay fixed when the schedule changes. S25–S29 cover analysis and repair. S17–S24 retain their application and release criteria. The [M numbers](ARCHITECTURE.md#proof-obligations) name mathematical obligations. Work on M6–M8 can proceed alongside language tooling.

## 0.3 — Share language analysis

The CLI and server should answer the same questions about a complete contract. Keep the editor's error recovery and the verifier's strict acceptance rules separate.

**S25. Bind a submission to one immutable set of inputs.** Capture the source, reviewer-selected goal, program bytes when required, review lock, approved imports, toolchain and policy. Derive the goal identifier and the model from one immutable representation. For every decoded goal, check that the reported identifier names the goal actually sent for verification, including on rejection.

First fix the shared event list in the [execution test generator](../tests/contract_cases.py). Generate `wasm-table` and `wasm-actual` in both orders and replay them from separate goal files. `wasm-table` must still expect 28 and reject the observed 29 at line 14. `wasm-actual` must pass with its revised observations and a distinct goal identifier. Rerun the [0.2 contract controls](VALIDATION.md#contract-controls) and the [14 replay comparisons](../experiments/execution/README.md#editing-a-trace). Account for changes in identifiers separately from changes in decisions.

**S26. Expose obligations through the frontend.** Start with the existing Lean frontend. Keep the [plan reader](REPLAY.md) and [contract grammar](LANGUAGE.md#contract-grammar) distinct even though both use `.ent`. For each of `reviewed`, `affine` and `wasm`, let both clients query the same names, rule signatures, source ranges and typed applications. Return the required premise, supplied evidence, blocking reason and affected roots as structured data. Keep file access, LSP messages and editor settings outside Core and proof rules.

| Public control | Required explanation |
| --- | --- |
| [Paused reader](../contracts/paused.ent#L11) | Identify the empty `join.branchB` slot and the required `Reader.Right`. Preserve the five checked steps and keep the root open |
| [Branch family](../contracts/family.ent) | Show the distinct `factor` and `observe` steps generated from the same certificate at [line 19](../contracts/family.ent#L19) |
| [Boundary trace](../contracts/neighbor.ent) | Map nine events to one `execute` proof. Change the fourth event to expect 0 after the trap in both inputs. Locate the observed 3 at [line 9](../contracts/neighbor.ent#L9) and leave the whole proof unapproved |
| [Repeated calls](../contracts/repeat.ent) | Resolve both uses of `call` to the same declaration, distinguish the two argument slots and identify the intervening frame requirement |

**S27. Provide interactive analysis.** Begin with full document synchronization over standard input and output. Recover at declaration boundaries so an incomplete edit leaves independent declarations navigable. Compare complete inputs against strict parsing and elaboration. Distinguish an assembled step, a type-checked step and a step checked by the kernel. Keep diagnostics after a gap separate from the checked prefix.

Provide syntax highlighting without a running server in VS Code and Neovim. Use standard LSP diagnostics, hover, definition, document symbols and contextual completion. Resolve `call` as a proof name or a trace keyword according to context. Test tabs, CRLF and invalid non-ASCII input when converting [source spans](LANGUAGE.md#contract-grammar) to editor positions. Clear obsolete diagnostics and keep navigation responsive while verification runs.

**S28. Show only results that still apply.** Analyze unsaved text locally. Run verification separately on explicit request against a saved source and the selected review inputs. Opening a document must never launch a workspace build or execute submitted code. Keep session identifiers and display data outside the [proof bundle](AUDIT.md#hand-off-a-proof).

Bind the response to the document revision, open session, request, command and inputs actually read. Clear stale results on edits, changes to external files or policy, cancellation and worker restarts. Recheck the inputs and active request before displaying an approval. If freshness is uncertain, label the result as historical.

Preserve the [command's verdict](AUDIT.md#inspect-and-repair). Distinguish `ACCEPTED` from `AUDITED`. State whether the auditor checked embedded bytes or also compared a selected local file.

### 0.3 exit test

Run the following in VS Code and Neovim using only public fixtures and standard LSP features for navigation and diagnostics.

1. Repair the paused reader under `reader17`, verify the [repaired source](../contracts/covered.ent) and reject the [wrong exposure](../contracts/stale.ent). Have a second process audit the bundle with the server stopped.
2. Verify [the boundary trace](../contracts/neighbor.ent). Replace the image at the same path, changing the data byte from 42 to 43. Withdraw the old approval. The old digest must fail at input comparison. With a reviewer-selected new digest and the old expected return, `check` yields `TYPED` but verification must reject the first call at line 6.
3. Deliver responses after cancellation, a worker failure, a document close and reopen, and an edit followed by an undo. Keep editing usable. Require zero stale approvals and successful positive controls. Compare the goal, outcome, checked steps, dependencies and policy with [clean CLI verification](AUDIT.md#inspect-and-repair).

Record client versions, diagnostic locations, time to first useful feedback, verification time and cancellation cost separately. Use the [audit measurements](../experiments/authoring/README.md#audit-cost-and-limits) only as a baseline for replay. Test semantic highlighting and event navigation in 0.3.x. Consider protocol extensions only for tasks the standard features cannot express.

## 0.4 — Repair a proof without changing the claim

**S29. Offer reviewable repairs.** Use S26 to show the goal at the cursor and the available evidence for each open slot. Let the author compare [coverage](../contracts/covered.ent) with [direct exclusion](../contracts/exclude.ent) for the same reader goal. Preview the declaration and its use together. For affine contracts, test the [certificate producer](../experiments/authoring/README.md#suggest-a-certificate) as an optional source of untrusted candidates.

Reject a suggestion if its source or review inputs have changed. Preserve unrelated text. Never edit the independent goal, change the policy or issue a bundle as part of a repair. Verify the actual edited document. A new expected result after a program change starts a separate claim.

**Exit test.** Compare manual repair, editor assistance and assistance with candidate generation on matched tasks. Include a bad witness, a missing branch, a stale edit and an intentional change in requirements. Record incorrect suggestions, rejected edits, unresolved cases and the work to recover the original guarantee. If a proposed edit cannot preserve the claim, explain the missing evidence and leave the change to the author.

## 0.5 — Cross the application boundary

Make each rule name its input state, ownership, result identity and failure mode. Expose those premises through the same analysis service. Keep execution and observation separate until a concrete refinement relates the caller's returned data to the feasible set. A proof of field multiplication alone cannot establish recovery.

- **S17–S18.** Prove M6 with explicit domains, units and rounding for a bounded sampler or projection. Test a boundary input and a failed domain premise. Identify any remaining gap to floating-point code.
- **S19.** Establish M8 for one actual scheduling transition, including identity, ownership, cancellation and accounting. For each concrete step in scope, exhibit a matching model transition that preserves the safety invariant. A finite trace or an editor cancellation test alone cannot establish this result.
- **S20.** Establish M7 across splitting, pruning, pausing and resuming a finite search. Combine feasible witnesses and summaries with the real transition. Require evidence for every discarded region. Replay the competing direct exclusion derivation on the same model.

**Exit test.** Carry the reader through five outcomes. Start with a witness for `00` under A and an unresolved B. Complete the search, then justify the same answer early with work pending. At a new exposure, make `11` feasible under B and [prove a conflict](../contracts/conflict.ent). Exercise inconsistency and a genuinely unresolved case separately. Refuse a stale epoch. Trace each decision to the responsible premise in the CLI and editor. Report how many valid confirmations approximation loses. Do not infer camera coverage or elapsed-time guarantees.

## 0.6 to 0.9 — Test changes across projects

Use these milestones to collect evidence for S21–S24. Keep a clean, independent replay available at every stage.

| Target | Experiment | Acceptance check |
| --- | --- | --- |
| 0.6 | Measure incremental analysis, reuse of prepared modules and [verified trace prefixes](../experiments/execution/README.md#editing-a-trace) separately | Compare unchanged, changed and stale prefixes. Include checkpoint construction, validation and kernel replay in elapsed time. Disable any path that disagrees with clean replay. Retain full replay when reuse saves no time |
| 0.7 | Explain the impact of changing a definition, witness, observation, binary or policy across files | Predict affected claims before each [controlled change](ARCHITECTURE.md#what-can-change-independently). Compare predicted and actual dependencies, missed invalidations and avoidable rechecks. An old derivation may suggest a repair but carries no current approval |
| 0.8 | Have an independent author install the tools and maintain a contract in a non-QR project | Start with the [status-byte example](../experiments/status/README.md), then use a separately selected crate and a new guarantee. Record setup, assistance, failures, resource use and edits without changing Core |
| 0.9 | Rehearse offline distribution, upgrades and editor compatibility | Reproduce results on a second installation. Test earlier bundles, unavailable client features, server restarts and migration failures. Publish which combinations work and which fail explicitly |

## 1.0 — Demonstrate reuse and maintenance

- **S21. Reuse.** Apply the full [change matrix](ARCHITECTURE.md#what-can-change-independently). Require agreement with independent clean replay on conclusions, assumptions and policy. Show at least one unaffected proof reused and one affected proof rejected. Measure the net cost including reconstruction. Disable unsound reuse.
- **S22. Applications.** Deliver two distinct Qristal cases tied to real callers. Candidates are a one-way persistence guarantee and an interrupted recovery decision. Document the entry point, actual return, scope and negative case for each. Deliver an independently buildable non-QR crate with different data and a user-authored contract, without QR imports or Core edits. For example, several sensor faults might produce the same public status. The existing telemetry and status-byte examples are preliminary studies.
- **S23. Effort.** Run the [matched-effort study](RESEARCH.md#matched-effort) and [authoring and repair study](RESEARCH.md#authoring-and-repair). Hold the guarantee and assumptions fixed. Compare direct Lean with Entalith. Then compare the same Entalith tasks with the CLI alone, with LSP assistance and with optional candidate generation. Publish setup and recurring costs, failures, unsupported inputs, assistance and exact trusted dependencies. Obtain independent installation and replay. Require a repeatable reduction in integration or repair work on both domains. Shorter source alone leaves the interface experimental.
- **S24. Compatibility.** Freeze the supported grammar, interpretation defaults, inference rules, diagnostics, policy profiles, bundle schema and compatibility matrix. Supply a migration or explicit rejection test for an earlier bundle. Recheck licensing and the reporting channel, then verify installation and release provenance before distribution.

**Release test.** A reviewer with the public repository, documented input revisions, approved toolchain and independent challenge can reproduce all three application results without an editor or private files. The reviewer changes one dependency, locates the precise broken obligation and checks the repaired result. Require zero false approvals in the published negative suite and successful positive controls. Passing a finite suite does not establish general soundness.

## Scope limits

The CLI and offline audit remain the reference workflow. Editor support begins experimentally in 0.3. At 1.0, list a client feature as stable only where the two-client tests, stale-result controls, compatibility checks and independent repair study support that claim. Keep unqualified features experimental. Editor adoption cannot satisfy a missing application proof or waive S21–S24.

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
