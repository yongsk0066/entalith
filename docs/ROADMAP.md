# Roadmap to 1.0

Can a reader recover the same answer after a program changes? If the answer is lost, can a reviewer tell which premise failed and see two records that make the loss unavoidable?

**Available in [0.8.0](../CHANGELOG.md#080).** Follow a [selected hit and a Rust literal](../experiments/application/README.md) through a reversible edit and a loss of information. Check an [encoder table](CODEBOOK.md) once for several readers. Reproduce the [two-axis chart result](../experiments/callers/README.md#trace-the-chart-through-graph-reduction) when duplicate rows move. The [first independent trial](../experiments/application/EFFORT.md) succeeded on all twelve decisions but found higher recurring times with Entalith in both domains.

**Next in [0.9](#09--rehearse-independent-distribution-and-upgrades).** Follow an edit from the first affected premise to independent review. Reproduce the result on a second platform. For [1.0](#10--demonstrate-reuse-and-maintenance), test whether independent maintainers can finish that work faster than with direct Lean in both domains.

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
| [0.6](#06--make-a-second-review-cheaper) | Review an edit while another document remains usable | Independent replay, measured build cost and a strict prefix proof |
| [0.7](#07--explain-and-reuse-a-proof-across-files) | Trace an invalidated premise across files and reuse an unaffected proof | Typed evidence edges and the change matrix |
| [0.8](#08--let-an-independent-author-test-the-language) | Hand off a maintained application in another domain | Two caller-linked cases and an outside author |
| [0.9](#09--rehearse-independent-distribution-and-upgrades) | Predict what an edit breaks, check a repair or conflict and repeat offline after an upgrade | Checked relations between claims, three application handoffs and independent installations |
| [1.0](#10--demonstrate-reuse-and-maintenance) | Maintain a guarantee through unseen edits and reproduce all three results | Agreement with clean replay, independent maintenance trials and a tested compatibility policy |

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

The [reuse design](REUSE.md) distinguishes per-graph proofs and session builds from the application and distribution tests in 0.8 and 0.9. Keep the source-only verifier and offline auditor runnable at every step.

### 0.6 — Make a second review cheaper

**Implemented for successive edits.** Check the [reader](SESSION.md), interrupt and finish the [sampler](SAMPLING.md), and change a [Wasm event](../experiments/session/workload.py). A session reply reports the compiled and restored modules when the build completes. Verification reconstructs the proof against the selected goal, and a separate auditor needs only the handoff and an approved installation.

- **[Verifier](ARCHITECTURE.md#reuse-compilation-within-a-review).** One private compiler store, a new Lean process per request, fresh replay for each proof. The measured comparison covers a compiled native entry point, clean builds, the current CLI batch and a mixed internal batch. A recipient can discard the session. The editor keeps fresh verification and its own [bounded analysis queue](../server/scheduler.py). Both clients tested repair during verification, cancellation, mismatched saves and recovery. The [queue model](../experiments/session/README.md#how-long-can-a-pending-key-wait) bounds preceding work under continuous arrivals.
- **[Strict history](../experiments/session/README.md#what-can-cross-a-pause).** Proved success and first-refusal laws at arbitrary splits and the insufficiency of a final interactive state when an ignored refusal can be inserted. Nine changed prefix types reject the old proof. Twelve edited submissions reject the earlier packet, including changes that still allow the same answer. In the [0.6 measurements](VALIDATION-060.md#session-controls) at 124 events the continuation reduced the median final term check from 21.01 to 2.59 ms but won only two of five total comparisons. Stored checkpoints stay off.
- **[Other controls](../experiments/session/README.md).** Compare four scheduling and encoding combinations. The raw Lean goal decoder agrees on 271 directed observation cases and all 47,175 single-byte substitutions of a separate test input. [Two caller targets](QRISTAL.md#production-path) and the first chart returns are recorded. The tests use prescribed geometry. See the [next milestone](#07--explain-and-reuse-a-proof-across-files) for the observation driver and checked returns. Precision on production data and source-to-return proofs remain open.

**Exit for this scope.** [The three comparisons in 0.6](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/session/README.md#successive-reviews) charge preparation and preserve the one-shot source path. On the 15-request workload a session beat clean builds in five of five pairs with a median paired speedup of 5.63×. Cumulative time was lower at all 15 replies in each pair. Import reuse starts on the second request. In the full differential test all 336 canonical reports and 46 issued packets agreed. A [seven-bit contract](../experiments/session/README.md#five-layouts-one-answer) works at the source limits and loses its guarantee after a single projection edit. Compiler savings alone leave S21 open.

### 0.7 — Explain and reuse a proof across files

**Implemented for observation projects.** An [ordered four-file project](PROJECTS.md) exports one projection to two consumers. A third root uses an independent device. The reviewer supplies the questions and module order separately. A data-only packet binds the actual source and resolved edges. No editor, saved build or executable workspace configuration is required.

- **[Reuse and diagnose](../experiments/projects/README.md).** The kernel checks a shared term at each requested type. A later request can reuse a validated projection recipe. The [predeclared edits](../experiments/projects/PROTOCOL.md) compare unaffected roots, replacement proofs and stale bindings with reconstruction in separate kernels. The first failed edge identifies the producer and consumer. All 31 comparisons had the expected impact. All 30 changed bindings refused the old packet. The checker still visited 71 unaffected modules.
- **[Separate a profile](REUSE.md#where-meaning-lives).** The [shared module table](../audit/Modules.lean) can link checked proofs without observation semantics. The initial project profile exposes only projection claims. A [left inverse](../experiments/projects/Readback.lean) recovers the typed data from the actual contract and projection expressions. The observation verifier reads the selected goal independently in Lean and cross-checks it with the host. Fixed reference propositions, the aggregate path, twelve review changes and measured build and link dependencies test that separation. A complete review still governs every decision. The editor host remains Python.
- **[Follow the callers](QRISTAL.md#production-path).** Prove the selected join on two chart returns and exhibit a permitted solution after a clipped miss. Prove two directed cut bounds for a captured two-axis address result, including a movable unmarked vertex. These proofs still rely on the captured values. [The next application protocol](../experiments/projects/AUTHORING.md) fixes selection, assistance and the primary effort metric.

**Exit for this scope.** The fresh auditor rechecked both consumers and the independent heartbeat without hints. A projection edit made the alarm ambiguous. A separate proof [recovered Service](../experiments/projects/README.md#repair-one-consumer) under the revised model. The failed project issued no packet. In [the 0.7 measurements](https://github.com/yongsk0066/entalith/blob/v0.7.0/experiments/projects/README.md#what-paid-for-itself), shared declarations and proofs reduced the seven-edit total in all five pairs at fixed compiler reuse. Supplying an earlier packet reduced total time in one pair. The [0.8 repeat](../experiments/projects/README.md#what-paid-for-itself) found savings in five and two pairs respectively. S21 still needs the full change matrix and a maintenance comparison. See the [0.8 trial](#08--let-an-independent-author-test-the-language) for the first independent submissions.

### 0.8 — Let an independent author test the language

**Implemented for three finite handoffs.** An independent AI author and a separate AI recipient used the released 0.7 language and library. The [protocol](../experiments/projects/AUTHORING.md) came first. The [selection and digest commitments](../experiments/application/README.md#choosing-the-questions) were public before the changes were revealed. The [first eligible crate](../experiments/application/registry/README.md) was Syn. Its compiled wrappers exceed the execution profile's byte limit. We kept the selected function and checked measured returns. No new execution rule or Core edit entered the result.

| Handoff | What was checked | Where a stronger claim breaks |
| --- | --- | --- |
| [Interrupted join](../experiments/application/README.md#follow-the-hit-to-the-returned-bits) | The chart result, suffix and public reading agree. The ordinary proof transfers to all 4,096 assignments for each stored observation. | A missing mask bit permits two suffixes. A separate [clipped miss](../experiments/callers/README.md#a-miss-under-a-cap) still permits a solution. |
| [Relative address](../experiments/callers/README.md#trace-the-chart-through-graph-reduction) | Distinct row occurrences, directed cut costs, reduction, two masks and a chart selection agree on three recorded runs. | A vertex can move at excess five. Increasing one weight makes it stable in this case. An interruption can also leave a bit clear. |
| [Rust byte literals](../experiments/application/registry/README.md) | The ordinary proof recovers a bank before and after bit reversal. A [table proof](CODEBOOK.md) checks the encoder at every input. A separate [minimum layout proof](../experiments/application/registry/README.md#how-many-bits-must-an-archive-keep) gives 17 copied positions for one fixed layout shared by both writers. The reader must know which writer ran. | Case folding admits two banks. The proof concerns measured bytes. It cannot certify a compiler or a collection run. |

- **Architecture.** The [module table](../audit/Modules.lean) publishes a module's exports in one step. The [second project profile](CODEBOOK.md#what-the-extension-cost) introduces a universal provider guarantee with recovery and conflict consumers. Its implementation and additional proof work are separate from participant effort. The [helper comparison](../experiments/projects/SCOPE.md) reduced reviewer edits from six to two over seven layouts at the price of one unused grant in one layout. The exact ordered mode remains available. No new proof cache crosses requests.
- **Fixed-goal repair.** [Repair one narrowing step](REPAIR.md#repair-one-narrowing-step) without changing the question, reservation or proof route. The scheduler law determines the retained list. Verification rechecks the remaining history and the actual saved result. A correct transition alone cannot establish a final answer.
- **Independent work.** [Direct Lean and Entalith](../experiments/application/EFFORT.md) each delivered four positive results and two conflicts under the same questions. The median change took 21.685 seconds longer with Entalith on the join and 30.7735 seconds longer on literals. The comparison includes waiting, unsuccessful attempts and recipient checks. Both participants were AI agents on one host. The human study and a reproducible recurring saving are open.

**Exit for this scope.** The [three results](VALIDATION.md#application-controls) can be checked from published inputs. The relative address still uses a direct Lean study. S22 requires an independent distribution rehearsal and review of the measurement assumptions. S23 did not pass. Keep the original study and its direct baseline available for comparison.

### 0.9 — Rehearse independent distribution and upgrades

**Proposed.** Reversing the bits in a [Rust literal](../experiments/application/registry/README.md) preserves the requested bank even though one witness stops working. Folding case leaves two banks possible. A maintainer should be able to tell these changes apart, explain the first affected premise and send evidence that a recipient can check offline.

#### Start with the cost of a change

Keep the [0.8 trial](../experiments/application/EFFORT.md) as a regression case. It used 0.7 tools and two AI participants. Freeze new tasks, expected effects, independent goals and the [comparison protocol](RESEARCH.md#authoring-and-repair) before trying improvements. Time the whole path through recipient diagnosis. Separate proof edits, compilation, measurement, transfer and review so a faster kernel check cannot hide more work elsewhere.

#### Carry evidence across an edit

Give the CLI and editors one account of [what changed](REUSE.md#six-records-with-different-lifetimes). The frontend compares the two interpreted claims and traces dependencies. The repair service proposes edits. The verifier reconstructs the current judgment from saved inputs and the reviewer's question. Record predictions before verification and compare them with clean replay afterwards.

Keep [repair under a fixed goal](REPAIR.md) separate from a change the reviewer authorizes by selecting a new goal. A candidate can supply a new witness. To use an earlier theorem as a premise, check that theorem and prove the relation to the new claim under the current definitions and policy. Neither path inherits approval.

| Change | Evidence to check under the current goal | Control that must stop reuse |
| --- | --- | --- |
| Reorder equations | Match each occurrence with its right-hand side, remap row combinations and recheck the witness | Missing occurrence or changed right-hand side |
| Restrict or extend feasible inputs | Check that the reading agrees on retained inputs. For a restriction, prove inclusion and exhibit a remaining input. For an extension, cover every added case | Empty restriction or new input with a different reading |
| Change the observation or encoding | Prove that the required reading survives on the relevant inputs, or rebuild from the new model | A matching example with a rival reading elsewhere |

Compare retaining a witness, transforming evidence and starting over on the same obligations. If a relation is missing, fall back to clean reconstruction. To establish ambiguity, check two feasible inputs with different readings. A failed search leaves the question open. Compare [total costs](REUSE.md#how-to-decide) before enabling reuse by default.

#### Make the handoff independent

Use the [relative address](../experiments/callers/README.md#trace-the-chart-through-graph-reduction) as a third project profile alongside observations and [codebooks](CODEBOOK.md#what-the-extension-cost). Select the question independently, bind the actual cuts, row occurrences and returned masks in data-only evidence and compare with direct Lean. Measure changes to parsing, editor roles, host decoding, type reconstruction and kernel dependencies before choosing a shared extension interface.

For all three applications, replay the published inputs and repeat collection independently. Compare tables, masks, readings and conflicting witnesses. Identify the executable, measurement tools and remaining assumptions separately from the proved claim. An [unsupported executable](../experiments/application/registry/README.md) can still yield measurements. Show exactly which link a reviewer checked.

#### Rehearse the release

Install the candidate on macOS arm64 and Linux x86-64. Repeat offline with documented dependencies and the approved toolchain preinstalled, a fresh account and no author cache. Exchange evidence in both directions, compare canonical results and verify each native product against its own build inventory. Exercise old packets, changed policies, interrupted installs and tampered products. Publish provenance, platform dependencies and a compatibility table with explicit refusals or tested migration under a new review.

Repeat the same judgments in batch and interactive review. Test VS Code and Neovim with capability fallback, version skew, stale edits, worker loss and restart. Close the editor and audit the saved result independently.

**Exit.** A separate installer reproduces all three handoffs, checks a repair, explains a conflict and recovers from a rejected upgrade without private state. Publish the held-out comparisons, failures and status of each condition below. A workload that loses time stays in the record. A missing result keeps the corresponding 1.0 condition open.

## 1.0 — Demonstrate reuse and maintenance

All four conditions are required. Link each decision to its tested scope, controls and unresolved cases in the [validation record](VALIDATION.md).

- **S21. Reuse.** Apply the full [change matrix](ARCHITECTURE.md#what-can-change-independently). Match clean replay on conclusions, assumptions, evidence and policy with zero missed invalidations. Report excess rechecks. Show an unaffected proof reused, an affected proof rejected and a net saving on a declared workload including preparation, lookup, validation and reconstruction.
- **S22. Applications.** Deliver [two Qristal cases](QRISTAL.md#production-path) tied to distinct real callers and an independently buildable non-QR crate with a user-authored contract, no QR imports and no Core edits. For each, reproduce the link from actual input and return to the claim, name the remaining assumptions and check a counterexample to a stronger interpretation.
- **S23. Effort.** Run the [matched-effort](RESEARCH.md#matched-effort) and [maintenance](RESEARCH.md#compare-the-work-through-handoff) studies at equal guarantees and assumptions. In **each** domain, show that independent participants repeatedly reach a correct decision and diagnose an unseen change sooner than with direct Lean. Include outside human maintainers and report AI trials separately. Isolate the effects of the CLI, editor and generator. Publish setup costs, break-even points if any, failures, assistance, unsupported cases and trusted dependencies.
- **S24. Compatibility.** Freeze the supported grammar, interpretation defaults, rules, diagnostics, policy profiles, packet schema and compatibility matrix. Audit an earlier bundle under its original review and demonstrate migration or explicit refusal on the candidate. Verify independent installation, provenance, licensing and the reporting channel.

**Release test.** Using the public repository, documented revisions, approved toolchain and an independent challenge, a reviewer reproduces all three results without an editor or private files. Change one dependency, locate the broken obligation and audit a repair. Then remove information and independently check the conflicting readings. Require successful positive controls and zero false approvals in the published negative suite. Passing a finite suite does not establish general soundness.

## Scope limits

The CLI and offline audit remain the reference workflow. Editor support remains experimental in 0.8. At 1.0, list a client feature as stable only where the two-client tests, stale-result controls, compatibility checks and independent repair study support that claim. Keep unqualified features experimental. Editor adoption cannot satisfy a missing application proof or waive S21–S24.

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
