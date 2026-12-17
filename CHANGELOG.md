# Changes

## Unreleased

Development toward [1.0](docs/ROADMAP.md#10--demonstrate-reuse-and-maintenance) retains the [0.9 verifier and packet formats](docs/COMPATIBILITY.md).

- [Revise an observation](docs/REPAIR.md#keep-the-contract-and-revise-the-facts) from the saved contract and selected questions. Review the proposal in the CLI or an editor. [Challenge a diagnosis](experiments/handoff/WALKTHROUGH.md#challenge-the-same-packet) even when the conflicting inputs check out.
- [Trace the individual exports](docs/PROJECTS.md#predict-an-edit) a consumer reads and compare the forecast with complete verification. [Prepare reviewer-owned imports](docs/PREPARATION.md) for separate invocations. No prior decision grants approval.
- [Check several input pairs against a single substitution](docs/CHANGE.md#check-several-inputs-against-one-map). Ask for a separate observation proof covering every odd XOR of those pairs. Establishing actual execution history still requires independent records.
- [Prove the algebra of repair and joint histories](experiments/handoff/RESULTS.md#what-the-algebra-permits) and compare candidate construction, packed checks and end-to-end costs. The simpler solver and standard row checks remain the defaults.
- [Rebuild three actual caller decisions](experiments/handoff/BUILDERS.md) and check a [second literal contract](experiments/handoff/escape/README.md). [Rehearse the outside study](experiments/handoff/REHEARSAL.md) with synthetic records. The [release conditions](docs/VALIDATION.md#milestone-evidence) remain open.

## 0.9.0

2026-12-17 · [Validation](docs/VALIDATION.md) · [Upgrade from 0.8](docs/AUDIT.md#upgrade-from-08)

- [Carry a proof to a changed model](docs/CHANGE.md) by checking its earlier derivation, a current witness and an affine substitution. [See exactly when one exists](docs/SEMANTICS.md#exactly-when-a-substitution-exists). Ask separately for evidence of a rival reading, a conflict or an empty domain.
- [Predict project impact](docs/PROJECTS.md#predict-an-edit) and compare with full replay. Trace a [conflicting bit](experiments/maintenance/DIAGNOSIS.md) to an earlier equation and [preview repairs](docs/REPAIR.md) in the CLI, VS Code and Neovim. Previous approvals cannot cross the change.
- [Check a corner address](docs/ADDRESS.md) against a selected graph, vertex and budget. The third project profile shares the graph driver with projections and codebooks.
- [Connect two small executable modules](experiments/application/registry/README.md#verify-the-consumer-of-the-measured-bytes) to the measured literal records. Execution of the full Syn wrapper remains unsupported.
- [Install and audit offline](experiments/distribution/README.md), reissue eight earlier examples and [exchange twelve packets](experiments/application/HANDOFF.md). The archive includes reviewed sources. Install the optional VSIX separately. Both packet formats retain their versions and refuse the other review.
- Compare [machine costs](experiments/maintenance/COSTS.md) with [48 AI decisions](experiments/maintenance/PILOT.md) on separate tasks. The main comparison found higher recurring costs in both domains. The [1.0 criteria](docs/ROADMAP.md#10--demonstrate-reuse-and-maintenance) remain open.

## 0.8.0

2026-12-16 · [Validation](docs/VALIDATION-080.md) · [Upgrade from 0.7](docs/AUDIT.md#upgrade-from-07)

- Check how [two applications](experiments/application/README.md) respond to a reversible change and to loss of information. Replay the submitted contracts, direct Lean proofs and counterexamples. The [independent AI trial](experiments/application/EFFORT.md) found higher median change times with Entalith in both domains. Human effort is unmeasured.
- [Prove properties of a table](docs/CODEBOOK.md) once and reuse them to certify either a recovered byte field or a conflict. The new project profile runs separately from ordinary observations. The [transfer proof](experiments/application/README.md#from-a-finite-table-to-the-contract) links the original study contracts to the measured tables. Build and collection remain separate checks.
- [Find a minimum archive layout](experiments/application/registry/README.md#how-many-bits-must-an-archive-keep) shared by the original and bit-reversing literal writers. The reader knows which writer ran. Check every reachable reading in Entalith and replay the separate Lean proof that 16 copied bits cannot suffice for that shared layout.
- [Authorize helper files](docs/PROJECTS.md#allow-a-helper-to-move) independently of public roots. The ordered selection remains available. Modules now publish their checked exports together.
- [Trace a returned hit](experiments/application/README.md#follow-the-hit-to-the-returned-bits) and [check graph reduction](experiments/callers/README.md#trace-the-chart-through-graph-reduction) on two recorded axes, including repeated rows, a permutation and a weight change that makes a vertex stable.
- [Repair an interrupted schedule](docs/REPAIR.md#repair-one-narrowing-step) without changing the selected goal or search route. Inspect the list of retained candidates, save the edit and recheck the entire proof.
- Reissue evidence under the new review. Single files still use packet format 1 and projects use format 2. The [project import field](docs/AUDIT.md#upgrade-from-07) is now `subject` in place of `branch`. Keep the original installation for earlier packets.

## 0.7.0

2026-12-16 · [Validation](docs/VALIDATION-070.md) · [Upgrade from 0.6](docs/AUDIT.md#upgrade-from-06)

- [Export and reuse a checked observation](docs/PROJECTS.md) in a multi-file project. Hand the sources and proofs to an offline reviewer and locate the first changed premise.
- [Infer a projection](docs/LANGUAGE.md#combine-branches) in a single file or [publish several](docs/PROJECTS.md#export-only-the-projections) from different epochs. The [translation proof](experiments/projects/Readback.lean) recovers every field of the input observation from its Lean proposition.
- Select a [separate observation verifier](experiments/projects/README.md). Compare its raw goal decoder, loaded modules and output with the four-profile driver.
- Recover [two fields from a damaged checksum](experiments/checksum/README.md#recover-two-fields). Prove when the joint claim follows from the individual answers and check counterexamples to the ambiguous answers.
- Check [two pinned caller returns](experiments/callers/README.md) against directed cuts and recovered codewords. Test the limits of a partial search.
- Issue new packets under the revised lock. Existing single-file commands retain format 1. Projects use format 2. Both require the original review for an older packet.

## 0.6.0

2026-12-15 · [Validation](docs/VALIDATION-060.md) · [Upgrade from 0.5](docs/AUDIT.md#upgrade-from-05)

- [Review successive edits](docs/SESSION.md) with `bin/entalith session`. Reuse reviewed compiler products for one session. Compare canonical reports and packets with clean builds, then audit the packet in a separate process. The source grammar, proof rules and packet format remain unchanged. The lock and analyzer installation change.
- Keep navigation and repair previews available during an independent verification. [Recover after a mismatched save](docs/EDITOR.md) with a full replacement or reopen. Use the same recovery locations with and without a selected goal. Completion choices now come from Lean.
- [Compare the costs](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/session/README.md) of a clean review, a session, a native driver and batches. For 15 successive requests the session took a median of 33.74 seconds, down from 188.57 seconds for separate builds on one machine. Check strict continuations at every split, compare a Lean decoder on raw observation goals and exercise [two Qristal callers](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/callers/README.md).
- Added a [continuation and observation study](docs/REUSE.md#a-proof-that-can-travel) with checked positive and negative goals. A [population change](docs/REUSE.md#six-records-with-different-lifetimes) tests why unchanged declaration names can mask a changed interpretation.
- Added controls for the verifier's Python imports and revised the [0.6–1.0 roadmap](docs/ROADMAP.md#06-to-09--test-changes-across-projects).

## 0.5.0

2026-12-15 · [Validation](docs/VALIDATION-050.md) · [Upgrade from 0.4](docs/AUDIT.md#upgrade-from-04)

- [Prove a sampled decision](docs/SAMPLING.md) about the return of a selected Wasm function. Supply an independent `entalith.sampling/1` goal. Compare direct exclusion, complete exploration and early success. Conflict and inconsistency are separate claims.
- [Check the program](docs/SEMANTICS.md#from-bytes-to-possible-worlds) by recovering masked sums from decoded Wasm. This admits different evaluation orders and masks that agree for calibrated inputs. An unsupported operation still fails even if a test engine observes the same outputs.
- Added [directional error bounds](docs/SEMANTICS.md#a-bound-in-eighths-of-a-code), a simulation of the executable reservation controller and proof of coverage through cancellation, pause, resume and pruning. The supported sampler uses whole codes with ties rounded up. Both screens [check return spacing](experiments/sampling/README.md#what-if-only-the-endpoints-change) before retaining a rival. Actual device scheduling and physical coverage remain open.
- Draft ordinary contracts with [`bin/entalith-search`](docs/SAMPLING.md#ask-for-a-draft). Inspect a candidate, reservation count or job in the CLI, VS Code or Neovim. [A paused proof](contracts/sampling/paused.ent) can [refute a different request](contracts/sampling/refuted.ent) before it settles an answer. [Repeat the experiment](experiments/sampling/README.md) with another export and compare lost confirmations over 225 goals.
- The plan grammar, existing goal formats and proof packet format are unchanged. Verification uses a new review and a single typed subject for each request. Prepare a matching analyzer. Audit previous packets under their original review or reissue them from the original inputs. [Fresh verification of an existing reader](docs/VALIDATION-050.md#fresh-verification-cost-for-the-same-contract) took longer in all eight local pairs.

## 0.4.0

2026-12-15 · [Validation](docs/VALIDATION-040.md) · [Upgrade from 0.3](docs/AUDIT.md#upgrade-from-03)

- [Preview a proof repair](docs/REPAIR.md) in VS Code, Neovim or `bin/entalith-repair`. Compare coverage and direct exclusion under the same reader goal. Inspect the declaration, its use and any retired steps.
- Request [affine certificate candidates](docs/REPAIR.md#fix-a-certificate) explicitly. Retain valid digits, extend a correct proof prefix and inspect conflicting inputs when [a missing bit changes the answer](experiments/repair/README.md#a-missing-byte-in-two-formats). Confirmed changes update a buffer or a new source copy. Verification and packet creation stay separate.
- Added [matched repairs and stale delivery checks](experiments/repair/README.md), a replayable edit model and a finite comparison with independent enumeration. The source grammars, goal formats, policy and proof rules are unchanged. Prepare a new analyzer and issue fresh bundles for this review.

## 0.3.0

2026-12-15 · [Validation](docs/VALIDATION-030.md) · [Upgrade from 0.2](docs/AUDIT.md#upgrade-from-02)

- Added [experimental VS Code and Neovim clients](docs/EDITOR.md). Inspect a proof while editing and request fresh checking, verification or audit on a saved contract. A separate [delivery model and client experiment](experiments/editor/README.md) cover stale responses and independent replay.
- Added a [two-byte record](experiments/editor/flag/README.md) whose ready flag depends on store order, plus an editor exercise that replaces a bad checksum witness under a fixed goal.
- Added [shared analysis](docs/ANALYSIS.md) for contracts and registered plans. Inspect unresolved slots, generated steps and trace events before requesting verification.
- Fixed a shared event list in the execution controls. [One rejected case](docs/VALIDATION-030.md#compare-with-02) reported the identifier of a later goal. Replies after replay now identify the request decoded by Lean. Launcher refusals after input capture identify the supplied files by digest. The [new review](docs/AUDIT.md#identify-a-submission) requires fresh bundles.

## 0.2.0

2026-12-15 · [Validation](docs/VALIDATION-020.md) · [Upgrade from 0.0.5](docs/AUDIT.md#prepare-once)

This release includes the 0.1 development milestone and a [verified execution fragment](docs/TARGET.md). Use Python 3.11 or later and Lean 4.36.0. The grammar and proof bundles are experimental. Existing plan sources keep their original launcher. Bundle version 1 requires an exact review match. Audit older packets with their original approved checkout, or issue a new packet under this review.

### Execution and evidence

- Added `import wasm` with an independent `entalith.wasm/1` goal and an exact file. [Prove a store survives a trap](docs/LANGUAGE.md#write-an-execution-trace) without writing Lean or registering a module.
- [Rebuilt a standalone Rust crate](experiments/status/README.md) before and after a one-line change. The old claim failed at the predicted call. [Two assembler examples](experiments/execution/README.md#assemble-your-own-file) show how instruction order affects memory after a trap.
- Proved [decoder and typing correspondence](docs/TARGET.md#supported-binary-grammar), totality of the typed fragment, evaluator correspondence and the effect of an insufficient budget. Compared supported cases with [two separate engines](experiments/execution/README.md#binary-comparison).
- Composed [two calls](docs/TARGET.md#two-calls) on a read-only product and a stateful byte accumulator built from Qristal field arithmetic. Checked permitted writes, growth and a broken table. The proof excludes the compiler, production caller and graph module.
- Proved [exact state joins](experiments/execution/README.md#branch-joins) and [safe prefix reuse](experiments/execution/README.md#editing-a-trace). A public audit still replays the entire proof. Independent modules may build in parallel in the same fresh workspace.
- Retained all earlier plan and contract decisions. [The comparison](docs/VALIDATION-020.md#compare-with-01) records the changed closures and diagnostics.

### Contract language introduced during 0.1 development

The [0.1 record](docs/VALIDATION-010.md) covers the first [contract driver](docs/AUDIT.md) and the following results. This development milestone had no separate release tag.

- Added [authored contracts](docs/LANGUAGE.md) with explicit epochs, branch identity, interpretation, certificate data, checked bridges, composition and source spans. Independent JSON goals can describe new observations without a registry change.
- Proved agreement across branches of different widths. A [second certificate route](docs/SEMANTICS.md#public-observations) determines the observed value when raw values differ. Checked the original affine claim by a direct Lean equivalence proof. A [contradiction certificate](contracts/gate.ent) accounts for impossible branches while retaining the requirement for a feasible sample overall.
- Shared typed proof reconstruction and dependency checking between both drivers. New `check`, `verify`, `explain` and `audit` commands distinguish a well-typed contract from an accepted proof. Bundle version 1 requires the matching review. Legacy plans still use the separate plan driver.
- Added [conformance, mutation, offline and artifact controls](docs/VALIDATION-010.md#contract-controls). Matched the 0.0.5 reports under the revised lock and retained [the previous measurements](docs/VALIDATION-005.md).
- Exercised an unregistered [partial-checksum contract](experiments/checksum/README.md). Enumerated the entire record domain and tested how losing one bit changes the answer.
- Published a [paired edit study](experiments/authoring/README.md), explicit branch expansion and an optional external certificate producer. The producer and bundle reports never authorize a proof.

## 0.0.5

The first tagged source release builds on the 0.0.1 milestone. Use Python 3.11 or later and Lean 4.36.0. Try a [plan repair](docs/REPLAY.md) or [reproduce the validation](docs/VALIDATION-005.md). The language and review format are experimental.

### Changes since 0.0.1

- Proved a contract for the measured Wasm product export from its exact bytes, including initialization, execution and a separate polynomial long-division proof. Added optional kernel comparison with a supplied file and negative controls.
- Connected decoded sizes, page count and segment offset to Wasm initialization. Proved the call precondition survives prefix-preserving growth and checked two valid module edits in Lean and Node.
- Added general GF(2) certificate soundness, three affine examples and a checked net-flow route to the original graph goal. Compared all 26,624 tiny binary witness candidates with independent enumeration.
- Moved optional image comparison ahead of plan parsing. Added file-based CLI controls and a changed theorem body that fresh kernel replay must reject.
- Added review schema 2 for typed specialization with explicit premises, independent result definitions and a trace of actual substitutions. Checked the dependencies of substituted data even when a theorem ignores them.
- Retained the reviewed branch and column mapping in all three affine results. Moved Qristal flow lemmas outside the shared library and enforced the import boundary in tests.
- Compared one bounded state update and its error policy in direct Lean, reconstructed plans, WhyML with Z3 and Loom. Checked local correspondence and recorded the assumptions of each route.
- Added finite invariant replay with checked state and event coverage. Checked actual report values, freshness and coverage of the reader's permitted words. Characterized all reachable states and refuted weaker guards, extra jobs and unconditional progress.
- Unified the auditor and decoder byte encoding. Proved injectivity, length preservation and agreement of sequential and indexed reads.
- Tested the same Rust assertion with hax to Lean, hax to F* and Anneal. Proved the missing table index bound in a separate arithmetic model and checked the modeled writes against the actual data.
- Checked the source layers with Lean's header parser. Required reviewed module coverage and agreement with the launcher's import list.
- Checked staged source digests, the review summary, private path patterns, fenced examples and heading anchors. Cross-checked kernel counts and public plan measurements during replay.

### Compatibility

The [review schema](docs/LANGUAGE.md#reviewed-specializations) advances to version 2. Use the original launcher for schema 1. The plan grammar and Core sources are unchanged. All [47 baseline reports](docs/VALIDATION-005.md#compare-with-001) retained their decisions, diagnostics and dependencies.

### Earlier work included in this release

The [0.0.1 milestone](docs/VALIDATION-001.md) was available as source at commit `6a4a547` without a separate release tag.

- Established the project scope, evidence vocabulary and publication checks.
- Added a Lean study of net flow and inhabited recovery, finite output-set comparisons and two optional Wasm probes of pinned Qristal code.
- Defined proposed composition rules, frontend responsibilities, trust boundaries, research baselines and evidence required at each milestone.
- Compared Why3 task growth and specialization with Loom's choice interpretations in separate experiments. Checked two derivations of one recovery goal in Lean.
- Redesigned the proposed architecture around checked reconstruction and independent review. Added release tests for changing a dependency, auditing a result offline and measuring user effort against direct Lean.
- Implemented the standalone Lean Core, explicit scope and assumption transfer, typed reconstruction and a witness checker interface.
- Proved exactly what lower and upper sets imply about projected outputs. Added direct and covered proofs, a sensor fixture, two Qristal transfers and a proof relating mathematical array and memory lookups.
- Pinned the compiler-side lookup, both Wasm instruction inventories and the initialized table. Compared all byte pairs and repeated Qristal's extended formal checks.
- Added a restricted plan reader and a reviewer-selected replay command. Check the actual dependencies and axioms, recheck terms in a fresh Lean kernel and diagnose open premises. Added CI and negative controls.
- Completed the 0.0.1 local milestone and recorded the remaining execution obligations. Cross-checked all public plans in fresh processes and separated local and upstream CI jobs.
- Added Apache-2.0 and MIT dual-license files, a documentation index, a repository codemap and full replay prefix diagnostics in the public walkthroughs.
- Strengthened the replay policy for recursive partial definitions. Added controls for ordinary and axiom-dependent opaque proofs, native evaluation and partial implementations. Check the walkthrough output against the CLI renderer.
- Added public issue forms for replay problems and language proposals, with a separate route for private reports.
