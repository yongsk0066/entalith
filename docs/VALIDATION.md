# Validation during development toward 1.0

The released verifier remains [0.9.0](https://github.com/yongsk0066/entalith/blob/v0.9.0/docs/VALIDATION.md). The [development checks](#development-checks) use its same review and packet formats. They add independent AI reproductions, local preparation and new controls. No external human trial has run.

**Can a reviewer keep a claim after the input changes?** [Carry a proof to a new model](CHANGE.md) and [check a conflict](CHANGE.md#audit-a-loss). [Predict the effect on a project](../experiments/projects/README.md#predict-before-checking), check every selected module and compare the results. [Install the verifier](../experiments/distribution/README.md) and [audit twelve packets](../experiments/application/HANDOFF.md).

The [milestone table](#milestone-evidence) separates these tests from the four open 1.0 conditions. The [0.8 record](VALIDATION-080.md) preserves the earlier lock, measurements, comparisons and links to the previous releases. For old evidence keep the original verifier. See [migration from 0.8](#compare-with-08). The [0.9.0 release notes](https://github.com/yongsk0066/entalith/releases/tag/v0.9.0) are the place to check the main and tag workflow runs for the last release.

## Repeat the checks

Install the [pinned Lean](AUDIT.md#prepare-once). Run the local suite from this repository. Both the full suite and the separate three-way comparison require an [explicit Qristal checkout](../experiments/README.md#optional-qristal-studies) named `q` containing commit `32a1f7aeb52f8fdc4203a1220038c009104d770a`.

```sh
work=$(mktemp -d)
sh tools/check.sh --individual --report "$work/local.json"
sh tools/check.sh --qristal "$q" --individual --report "$work/full.json"
python3 -ISB tests/session_matrix.py --qristal "$q" --linked
```

The [review lock](../review/inputs.toml) has SHA-256 `19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07`. It covers 150 local inputs, including 132 Lean modules. The [catalogue](../review/challenges.toml) contains 16 challenges. Of [6 profiles](../review/profiles.toml), observations, codebooks and relative addresses have project entry points. [Replay tests](../tests/test_replay.py) compare the locked module set with the tree and Lean's parser and enforce the [layer boundaries](ARCHITECTURE.md#repository-layout). The independently selected installation and toolchain remain trusted.

[The runner](../tools/check.sh) builds the library, checks [Core](../tests/Core.lean) with `leanchecker --fresh` and exercises the plan, contract, sampling, session, project, scheduler and application controls. The two full reports are `full.json` and `full.json.contracts.json`. The plan suite uses 16 public plans locally and 19 with upstream. Both runs add five `--artifact` invocations including a match and a mismatch. [Check Core separately](CORE.md#build-and-check) without a second package or a neighboring project.

Repeat [sampling with rebuilt bytes](../experiments/sampling/README.md#repeat-the-checks), [the two clients](../experiments/editor/README.md#repeat-the-checks), [project measurements](../experiments/projects/README.md#repeat-the-checks), [session controls](../experiments/session/README.md#repeat-the-checks) and [the independent application builds](../experiments/application/HANDOFF.md) separately. The [test workflow](../.github/workflows/verification.yml) also uses short timing runs to check that each path works. The longer trials on an Apple M2 Max with macOS 27.3, Python 3.15.3 and Lean 4.36.0 include other desktop activity. Pairing and rotation limit some order effects. Timing comparisons remain local observations.

## Development checks

| Question | Measured evidence | Remaining limit |
| --- | --- | --- |
| Can an author update just the observations? | [Four edits and a separate recipient](../experiments/handoff/WALKTHROUGH.md). Four fresh audits, twelve incorrect selections refused, two misleading explanations detected | Public examples, one AI pair. The recipient chose questions before delivery |
| Does one substitution fit all the chosen inputs? | [Four literal maps and two join maps](CHANGE.md#prove-the-correspondence-in-entalith), each with a separate observation proof and a changed-bit control | Selected mathematical pairs. Program history and the rank calculation need separate checks |
| Can a client reuse analysis? | [Ordered obligations](../tests/test_obligations.py) and [two client checks](EDITOR.md). The [forecast](PROJECTS.md#predict-an-edit) found exactly 53 of 124 and 12 of 24 affected visits in the two matrices | All 148 visits still replay. A forecast cannot authorize a proof |
| What work was saved? | The [checked launcher](../experiments/handoff/RESULTS.md#repeat-with-the-checked-launcher) matched 96 handoffs including 64 refusals of old evidence. Across four edits with existing bases, prepared Entalith saved a mean 2.923 s against prepared direct Lean with both setups charged. Starting from source cost Entalith 15.342 s more | Scripted solutions. Earlier recordings favored different tools across rounds. Before assigning setup, each domain favored prepared Entalith in three of four rounds in the latest recording |
| Do the algebraic shortcuts hold? | [27 theorem roots](../tests/Handoff.lean), 2,360 declarations, only `propext` and `Quot.sound`. [Finite and timed controls](../experiments/handoff/RESULTS.md#build-a-candidate) test separate implementations | No default solver or wire format change |
| Which calls were rebuilt? | [Three application builds](../experiments/handoff/BUILDERS.md), a new [seven-byte contract](../experiments/handoff/escape/README.md) and [consumer theorem](../experiments/handoff/Token.lean) | The instruments, compilers, complete Rust writers, caller selection and field interpretation remain assumptions |
| Can the study distinguish a wrong diagnosis? | [Assignment, attempt and scoring tests](../experiments/handoff/REHEARSAL.md) using synthetic clocks and records | Registration, recruitment and timing remain open |
| Which installations can receive evidence? | [Migration, rollback and crossed questions](COMPATIBILITY.md) under the same review. The [change matrix](../experiments/handoff/MATRIX.md) includes separately modified reviews | Development interfaces remain experimental |

For the [reproducible controls](../experiments/handoff/README.md), keep the 0.9 measurements and their inputs unchanged. Use separate output files for fresh runs. The [proof workflow](../.github/workflows/verification.yml) and [offline exchange](../.github/workflows/exchange.yml) show the individual commands. The remaining sections below retain the earlier measurements unless a newer result is explicitly identified.

## Milestone evidence

| Roadmap | Checked result | Boundary |
| --- | --- | --- |
| S01 | [Choose review inputs and roots](REPLAY.md) independently of the plan and compare [two baselines](VALIDATION-001.md#same-result-through-different-proofs) | Selected closed statements |
| S02 | [Recheck Core alone](CORE.md#build-and-check) and [transfer two Qristal proofs](QRISTAL.md#theorem-reuse-in-001) | The application theorems require the pinned upstream inputs |
| S03 | [Inspect two binaries](../experiments/wasm/inspection.json) and [compare lookup representations](MEASUREMENTS.md#two-views-of-the-lookup) | Inspection alone establishes no compiler correspondence |
| S04 | [Decode to normal return](TARGET.md), including realizable initialization and polynomial arithmetic | One 903-byte image, 17 initial pages, at least that much memory and 768 intact bytes at invocation and the modeled instruction set |
| S05 | [Three sound GF(2) checks](SEMANTICS.md#binary-certificates) for arbitrary finite dimensions. [Net flow](QRISTAL.md#what-005-adds) supplies balance | Supplied system and graph. Physical feasibility and the concrete accumulator remain open |
| S06 | [Typed specialization](LANGUAGE.md#reviewed-specializations) with ordered laws and full argument dependencies | Closed declarations and explicit level zero. New interpretations still require Lean. User data can specialize an approved one |
| S07 | [One state change](COMPARISON.md#one-bounded-computation) with two error policies, and [three translation attempts](SOURCE.md) on the same source assertion | No external result entered strict replay |
| S08 | [Publication safety](SEMANTICS.md#publication-safety) for arbitrary finite traces plus constructive reachability of all 17 invariant states | Exactly two jobs, one possible epoch advance. Progress and an extra job are refuted |
| S09 | [Bounded declarations](LANGUAGE.md#contract-grammar) and positions, with independent decoding of the expected model | ASCII, explicit bit widths and fixed interpretations |
| S10 | [Factor and contradiction certificates](SEMANTICS.md#public-observations), a proved observation bridge, branch expansion and reviewed imports | The union must have a sample. Each branch must show agreement or impossibility |
| S11 | [Check, verify, explain and audit](AUDIT.md), including fresh verification and full packet comparison | Preinstalled approved checkout and toolchain. No proof cache or authorship guarantee |
| S12 | [Paired authoring](../experiments/authoring/README.md), [exhaustive small models](#contract-controls), real Wasm comparison and missing-branch repair | A finite study. Human effort and independent crate validation remain open |
| S13 | [Bidirectional parsing and typing](TARGET.md#supported-binary-grammar). [Engine comparison](../experiments/execution/README.md#binary-comparison) on 17,016 files in both Node and Bun | The relational grammar and step rules are the formal reference. Conformance to the complete standard remains outside the proof |
| S14 | [Evaluator correspondence](TARGET.md#evaluation-and-traps), [two-call composition](TARGET.md#two-calls) and [exact joins](../experiments/execution/README.md#branch-joins) | Loop-free code. Growth can succeed. [Four Wasm paths](../tests/Invocation.lean) use one continuation. A separate integer fixture measures proof replay |
| S15 | [Compiled accumulator](MEASUREMENTS.md#stateful-accumulation) stores a byte. An unregistered [boundary trace](LANGUAGE.md#write-an-execution-trace) observes a store before a trap | No compiler refinement or production QR invocation |
| S16 | [Checkpoint theorem](../library/wasm/Resume.lean), [14 edit comparisons](../experiments/execution/README.md#editing-a-trace), stale packets rejected | Fixed ABI and review. Cross-version proof reuse remains open |
| S17–S18 | [Fixed-point error bounds](SEMANTICS.md#a-bound-in-eighths-of-a-code), a sharp example and a two-way link from an actual return to feasibility | Two calibrated byte inputs. No physical completeness or floating-point claim |
| S19 | [Simulation of the scheduling transition](SEMANTICS.md#the-reservation-invariant) and retirement after cancellation, with an independent finite comparison | One serialized history, one outstanding ticket and a fixed epoch |
| S20 | [Coverage under interrupted search](SEMANTICS.md#coverage-at-a-pause) and [direct exclusion](SAMPLING.md#change-the-evidence-or-the-question) | A declared finite universe. No elapsed-time guarantee |
| S21 · bounded | [Change matrix](../experiments/handoff/MATRIX.md), [individual exports](PROJECTS.md#predict-an-edit), [shared proof](../experiments/projects/README.md#what-paid-for-itself), [measured setup](../experiments/handoff/RESULTS.md) and [seven requests through receipt](../experiments/handoff/BOARD.md) | Preparing imports saved time in all six rounds of each recording. Adding previous calculations cost 6.876 s in the first and saved 2.075 s in the [repeat](../experiments/handoff/BOARD.md#repeat-with-the-checked-launcher). Only three rounds in each favored that addition. The kernel still checked every required proof |
| S22 · reproduced within scope | [Independent AI builds of three calls](../experiments/handoff/BUILDERS.md) and an [additional Syn contract](../experiments/handoff/escape/README.md) | Two builders on one host. The executable links cover bounded consumers. Full Rust compilation and collection remain trusted |
| S23 · unmet | [48 earlier AI decisions](#independent-maintenance), [four new walkthroughs](../experiments/handoff/WALKTHROUGH.md) and [synthetic rehearsal](../experiments/handoff/REHEARSAL.md) | No outside human comparison or demonstrated recurring savings in both domains |
| S24 · partial | [Eight earlier reissues](#compare-with-08) and [0.9 compatibility, offline exchange and rollback](COMPATIBILITY.md) | No interface freeze, end-to-end reporting exercise or long-term compatibility promise |
| S25 | [Bind every decoded request](AUDIT.md#identify-a-submission) and [reverse the two event cases](VALIDATION-030.md#compare-with-02) | The installed tools, lock and hash function remain trusted |
| S26 | [Compare assembly to strict reports](#analysis-and-replay) and inspect four public examples | No proof approval by analysis |
| S27 | [Two clients](#editor-controls) exercise syntax, recovery, diagnostics, navigation and review during edits | Full document updates on local desktop clients |
| S28 | [Prove the delivery invariant](../experiments/editor/README.md#what-the-delivery-proof-establishes) and hold real approvals past four invalidations | Assumes observed changes. Host scheduling and arbitrary filesystem races remain open. S19 covers a separate controller |
| S29 | [Select and audit a proof repair](#proof-repair) with both clients under one independent goal | Bounded search, explicit selection and saved local files |

## Change controls

- **Proved.** [Transport](CHANGE.md#what-the-verifier-checks) relates all feasible inputs by a checked affine substitution and preserves the selected reading. Existence is a separate obligation. The [strict test](../tests/Change.lean) includes sufficient conditions for restriction, expansion and overlap. [The public rule](../language/Change.lean) supports one branch for transport. The more general lemmas do not supply an automatic translation.
- **Measured.** An [independent enumerator](../tests/test_change.py) classified 256 small goals before invoking the producer. There were 68 positive cases with no objection, 68 with a reading different from the request, 80 ambiguous and 40 empty. All 188 proposed objections passed strict replay at the selected negative claim. A different reading alone does not establish ambiguity. A rejected proof or exhausted search establishes none of these conclusions.
- **Measured.** For 4,096 ordered pairs of one-bit models, the producer agreed with independent enumeration of the matrices, shift and both inputs. With zero shift the counts for 0, 1, 2 and 4 maps were 3,008, 528, 488 and 72. Allowing a shift gave 2,568, 480, 688, 288 and 72 pairs with 0, 1, 2, 4 and 8 maps. The producer returned a zero shift whenever possible.
- **Exploratory.** Both models had a solution and the same unique reading in 968 pairs. Of these, 592 admitted a linear map, 232 more required a shift and 144 lacked even an affine map of this form. The [map test](CHANGE.md#what-the-verifier-checks) compares equation residuals and outputs off the feasible domain too. These are counts of syntactic models. They include different encodings of the same function.
- **Controlled.** At the profile limits of 32 inputs, 16 equations and 16 output bits, the solver handled 1,312 unknown coefficients including 32 shift bits. Strict replay accepted the reversed equation map and rejected the unpermuted coefficients. The same suite changes widths, equations, earlier source, sample bits and recipient selections. Even a valid prior proof cannot answer a new question on its own. [Change a real record](../experiments/application/HANDOFF.md) to test both positive transport and evidence of loss.
- **After the pilot.** The [dependency check](../experiments/maintenance/DIAGNOSIS.md) enumerated 514 conflicting pairs across eight edits. With both earlier proof choices, the CLI and both editors agreed on all 16 previews and their candidates passed separate audits. These tests reuse the pilot cases. A [separate machine repetition](../experiments/maintenance/followup/README.md) preserved the same evidence on the earlier development tasks. The translation gains on both losses did not repeat.
- **Additional assumptions.** The [subset study](../experiments/maintenance/DIAGNOSIS.md#what-would-an-extra-premise-buy) examines 1,536 combinations on those eight edits. It audits ten stricter questions and requires refusal of all ten sources and ten packets under the actual questions.

### Coverage of the substitution rule

**Proved.** The [range criterion](SEMANTICS.md#exactly-when-a-substitution-exists) characterizes representability for arbitrary dimensions given an earlier guarantee. This includes separate existence results for ordinary factors, directions and contradictions. The [strict audit](../tests/Change.lean) also checks [lost premises](SEMANTICS.md#which-prior-premise-did-a-conflict-lose) and [selection of additional premises](SEMANTICS.md#when-could-extra-premises-restore-an-answer). It replays 27 roots with 1,989 declarations, using only `propext` and `Quot.sound`. Use `python3 -ISB tests/test_change.py Change.test_strict_closure`.

**Exhaustive for a finite family.** [The two-bit check](../experiments/maintenance/affine_pairs.py) uses all 64 affine functions from two bits to two bits, both as equation residuals and as public readers. Of 4,096 systems, 457 per answer admit an input and determine that answer uniquely. Take all ordered pairs within each answer, including self-pairs. The second system is the current one. Compare all four inputs for each of 64 input substitutions and 16 linear combinations of the residuals.

| Feasible sets | Linear | Need a shift | No substitution | Pairs |
| --- | ---: | ---: | ---: | ---: |
| disjoint | 67,608 | 212,112 | 276,696 | 556,416 |
| equal | 38,920 | 39,204 | 72,792 | 150,916 |
| extension | 16,728 | 22,248 | 18,144 | 57,120 |
| overlap | 3,240 | 2,808 | 7,776 | 13,824 |
| restriction | 7,512 | 3,888 | 45,720 | 57,120 |
| Total | 134,008 | 280,260 | 421,128 | 835,396 |

For the 414,268 pairs admitting a substitution, [the zero-input test](SEMANTICS.md#can-a-map-send-a-chosen-input-to-a-chosen-predecessor) separates linear maps from those requiring a shift. For each pair, compare all 16 choices of one current input and one earlier input with the images attained by the passing maps.

| Reading at zero differs | Current zero permitted but earlier zero excluded | Pairs |
| --- | --- | ---: |
| no | no | 134,008 |
| no | yes | 11,016 |
| yes | no | 188,568 |
| yes | yes | 80,676 |

Of 6,628,288 individual input correspondences, 2,144,128 are attainable.

The independent integer tables, the range criterion and the producer agreed on every pair. All 421,128 failed transfers gave a current input and a parity of the previous output that rules out its unrestricted reading. The enumerator checked that parity on **all** previous inputs. These are tests of search and explanation, without a kernel call per pair. They give no estimate of prevalence or speed on application changes. Even equal solution sets can fail this rule, and disjoint sets can admit it. Reproduce with `python3 -ISB experiments/maintenance/affine_pairs.py --check`.

## Independent maintenance

**Measured.** Four author and recipient pairs used the [published protocol](../experiments/maintenance/PROTOCOL.md). All 48 decisions were correct, including the diagnosis, with no external proof assistance, false approvals or timeouts. The primary Entalith workflow took longer through independent review in both domains. The secondary result for joins is [sensitive to a delay](../experiments/maintenance/PILOT.md#sensitivity-to-interruptions). There were no human participants.

**Replayed.** [Rebuild and check](../experiments/maintenance/PILOT.md#reproduce-the-decisions) twelve Rust program tables covering 26,112 rows, then inspect the submissions. All 16 Lean theorems and 16 Entalith proofs agreed on the selected questions within each task. All 32 stale controls failed at the intended binding. The original 16 conflict pairs produced separate negative proofs after timing. A different workspace audited 16 positive and 16 negative packets. This does not authenticate historical clocks or formalize the Rust executions.

## Application controls

The [handoff](../experiments/application/HANDOFF.md) separates three actions. Audit data with a selected question, check a Lean theorem about captured values, then repeat [the collection](../experiments/application/README.md) from pinned inputs. Only the first needs just the installed verifier and the required imports.

| Caller | Checked result | Counterexample to a stronger reading |
| --- | --- | --- |
| [Interrupted join](../experiments/application/README.md#follow-the-hit-to-the-returned-bits) | The first selected hit determines suffix 1 before and after rotation. [The link](../experiments/application/Measured.lean) uses the captured table. | A clipped miss still permits a solution. Dropping a bit admits suffixes 1 and 5. |
| [Relative address](ADDRESS.md) | 24 of 25 corners stay fixed before and after row reversal. Raising a weight fixes all 25 at excess five. Check each occurrence and both directed cuts. | Vertex 3 moves in the first two cases. The stable set can change with the budget. |
| [Syn literal](../experiments/application/registry/README.md) | The archive determines the input bank `010` even after reversal. [A second profile](CODEBOOK.md) reasons over encoder rows. | Case folding makes 66 and 98 indistinguishable across banks. |

[The proof comparison](../experiments/application/comparison.json) and [certificate build](../experiments/address/results.json) record concrete versions and judgments. Collection, linkage to production calls and fidelity of the measured executable remain assumptions. [A small Wasm consumer](../experiments/application/Consumer.lean) has its own execution argument. The larger Syn wrapper is outside the supported fragment.

## Project controls

**0.9 baseline.** [The prospective test](../experiments/projects/README.md#predict-before-checking) freezes predictions before replay. In 31 comparisons, 53 of 124 visits changed, including 39 without a current proof, eight changed statements and six changed derivations. The forecast flagged 55, missed none and included two extra consumers. Six visits carried an unknown status. These categories and the [post-replay dependency comparison](../experiments/projects/README.md#check-the-predictions) answer different questions. Strict replay still visited all 71 unchanged modules.

[Additional controls](../tests/test_impact.py) change a projection, encoder and relative address. [Change the review](../experiments/projects/README.md#change-the-review) to test the environment separately. [Compare entry points](../experiments/projects/README.md#measure-the-entry-points) before adding a new profile. [The seven-request comparison](../experiments/projects/README.md#what-paid-for-itself) charges the first build and records memory, transfer and independent review. Shared terms saved time over shared declarations alone in four of five successive comparisons and in all five batches. The one loss outweighed the four successive savings. Decoding a previous packet remains optional.

## Session controls

[Compare source, session and native execution](../tests/session_matrix.py) on 87 ordinary plans, 15 plans under a distinct test review, 144 contracts and 90 sampling cases with the approved upstream. Compare the canonical report even on refusal, and packet bytes for each eligible approval. All 336 reports and 46 packets agreed. [Successive reviews](../experiments/session/README.md#successive-reviews) compare separate commands, compiled imports and a linked driver including setup.

- **Proved.** In the [cut study](../experiments/session/README.md#what-can-cross-a-pause), any strict run can be split at any event. A final interactive state cannot recognize strict success when a refused step can be inserted without changing it. Fresh kernel replay checked 11 roots over 3,096 declarations under the two permitted axioms. All nine mismatched prefix applications failed at the type check. Compare the [total cost](../experiments/session/README.md#cost-of-checking-a-continuation) of resuming with fresh checks. Stored checkpoints remain disabled.
- **Measured.** [Thirteen submissions](../experiments/session/changes.json) include twelve changes of input. The old packet failed on all twelve. A previously safe narrowing becomes invalid at a band that admits a rival. The separate conflict claim then succeeds. The [independent observation decoder](../experiments/session/README.md#independent-goal-bytes) matched 110 canonical targets and 161 refusals. In a separate exhaustive test, both implementations agreed on all 47,175 single-byte substitutions of one canonical goal. The 48 accepted edits mapped to 41 distinct goal digests.
- **Measured.** The [five-layout example](../experiments/session/README.md#five-layouts-one-answer) proves a fixed seven-bit observation at the source limits. Independent enumeration covers 327,680 solutions. A one-bit projection edit admits two distinct answers. Only the original proof issued a packet, and it failed under the altered goal.
- **Measured.** [Rebuild a standalone status-byte crate](../experiments/status/README.md#review-an-in-place-rebuild) at the same paths. Changing the executable alone fails the image binding. Selecting the new image while retaining the expected events fails at line 13. Revising the claim and then restoring the original selects two distinct approvals. All five reports and three packets match fresh runs.
- **Transferred.** [Offline checks](../experiments/distribution/README.md#cross-platform-rehearsal) compare canonical packet bytes and independently audit twelve data files under the same review. A new process rebuilds imports. [The earlier ARM container run](VALIDATION-080.md#session-controls) used the same physical machine.

## Sampling controls

- **Independent statement.** [The hand proof](../experiments/sampling/Reference.lean) uses pointwise exclusion. Two further Lean proofs use a full and a summarized history. [The replay test](../tests/SamplingReplay.lean) reconstructs the dependencies of 15 original test roots. It compares each of the three types with the frontend translation for 17 inputs. The original request and a change of the credit policy have the same proposition. The other 15 differ. Changing credits still invalidates the packet's goal identity. The [post-0.5 study](REUSE.md#a-proof-that-can-travel) adds 14 separate roots, a resumed-goal check and four endpoint checks outside these counts. [Two more roots](../library/search/Retention.lean) cover retention repair.
- **Program equivalence.** [The engine comparison](../experiments/sampling/README.md#program-variants) distinguishes recognition from agreeing on the entire byte domain. [The evaluator](../tests/MaskedGrid.lean) matches 22,308 host returns for 2,028 programs. The recognized 1,248 implement the specified operation. Among the refusals 624 differ on at least one byte pair and 156 append an unsupported operation that preserves the result.
- **Execution and search.** [These controls](../tests/sampling_cases.py) include changes on one side and on both sides of the review. The 16-candidate, 124-event proof passes. A 125th event fails. The [independent state model](../tests/search_oracle.py) checks 868 commands from each of 96 reachable states. All 192 successful transitions and 83,136 refusals agree. [The Lean test](../tests/Transactions.lean) also checks that a refusal leaves every stored field unchanged. This finite comparison complements the simulation theorem.
- **Return spacing.** [Two equivalent observations](../experiments/sampling/README.md#what-if-only-the-endpoints-change) give the same survivor list. The [Lean comparison](../tests/Bands.lean) runs 512 observations at all 2,041 ideal sums and both screens. A [separate sweep](../experiments/sampling/README.md#all-observation-bands) checks every legal band against independently constructed unions of singleton returns. The six additional replay controls include a band without any even return, an extra survivor and a direct proof of the same goal.
- **Decision bounds.** [An independent enumeration](../tests/search_oracle.py) assigns each of five candidates to the seen list, the queue or neither. Two pairs share outputs. The enumerator tests every subset of pending candidates, totaling 1,024 completions over 243 frontiers. [Lean](../tests/Decisions.lean) agrees on all 1,458 requests for a forced result, possibility and settlement. These include a byte no candidate can give. [One formal refutation](../experiments/sampling/Reference.lean) rules out inconsistency while the overall answer remains unresolved.
- **Analysis and replay.** [The shared comparison](../tests/analysis_cases.py) checks the assembled steps, matched arguments and first frontend issue against strict replay for every sampling case. It checks the full candidate and event view wherever replay supplied one after calibration. The table pairs each preview state with the result of the subsequent command.
- **Two clients.** [Ten cases](SAMPLING.md#change-the-evidence-or-the-question), the rejected schedule and its saved repair, one replacement at the same binary path and two audits after shutdown give [15 comparisons per client](../experiments/sampling/README.md#editor-and-offline-checks). Both clients agree with the full independent CLI reports. In this study a paused search can have a proved cover and an open decision. A stale result stops the schedule before coverage.
- **Precision.** [The measured comparison](../experiments/sampling/README.md#how-many-confirmations-are-lost) fixes 225 inputs and checks four routes, totaling 900 decisions. A looser interval loses 42 of 144 true confirmations. The directional follow-up loses seven. No route falsely confirms any of the 81 cases with competing outputs.

| Sampling analysis | Accepted | Rejected | Open | Invalid | Typed | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Assembled | 18 | 45 | 7 | 0 | 2 | 72 |
| Blocked | 0 | 2 | 0 | 0 | 0 | 2 |
| Incomplete | 0 | 8 | 0 | 8 | 0 | 16 |
| Total | 18 | 55 | 7 | 8 | 2 | 90 |

Only 18 of the 72 assembled cases led to approval. The three proofs below reach the same independent proposition.

| Proof under [reader.json](../goals/sampling/reader.json) | Steps | Statement declarations | Total declarations | Axioms |
| --- | ---: | ---: | ---: | --- |
| [Complete](../contracts/sampling/complete.ent) | 4 | 2,291 | 3,051 | propext, Quot.sound |
| [Early](../contracts/sampling/early.ent) | 4 | 2,291 | 3,051 | propext, Quot.sound |
| [Direct](../contracts/sampling/direct.ent) | 2 | 2,291 | 2,668 | propext, Quot.sound |

The two scheduled proofs have the same dependencies despite different histories. The direct proof bypasses the ledger. The [sampling tests](../tests/test_sampling.py) compare the actual statement, review goal, image, axiom list and checked steps. These counts measure the declaration closure. They do not bound runtime.

## Analysis and replay

[Compare the two paths](../tests/analysis_cases.py) using the same independent goals and bytes in the 144 contract cases shared with 0.6. The [90 sampling cases](#sampling-controls) are counted separately. The three states in [the analysis view](ANALYSIS.md) describe the frontend. The columns describe the subsequent strict command including type-only controls.

| Analysis | Accepted | Rejected | Open | Invalid | Typed | Total |
| --- | --- | --- | --- | --- | --- | --- |
| Assembled | 28 | 23 | 0 | 0 | 3 | 54 |
| Blocked | 0 | 13 | 9 | 3 | 0 | 25 |
| Incomplete | 0 | 22 | 5 | 38 | 0 | 65 |
| Total | 28 | 58 | 14 | 41 | 3 | 144 |

The strict driver reaches the frontend in 140 of the 144 cases. For those cases the test compares the labels, rules, instantiated signatures, arguments, source spans, generated nodes and first frontend issue when present. Four reviewed image mismatches fail before parsing. Three of their sources assemble. The fourth also has a broken header and analysis reports it. Of the other 20 assembled rejections, each fails a proof condition. The test compares the verdict code and each assembled judgment with original plan replay for all 19 plans, including the open reader. Five additional [line ending controls](LANGUAGE.md#plan-grammar) exercise CRLF, leading and trailing carriage returns, a comment containing one and a carriage return between words. The last fails in both paths. Tests with broken records retain independent later definitions without assembling a recovered file.

## Editor controls

[Protocol tests](../tests/test_lsp.py) exercise cancellation, restart, stale files and version handling. [Both clients](../experiments/editor/README.md#change-a-program-or-a-project) use the same advisory producer as the CLI. A change proposal carries no approval. Re-read the selected questions and saved files before resolving an offer, then close the editor and run the independent commands. [Project forecasts](PROJECTS.md) and the subsequent comparison cannot issue packets.

[Client observations](../experiments/editor/README.md#client-measurements) include the setup and review paths. [Warm stdio](../experiments/editor/README.md#warm-server-timings) measures a different endpoint. [Delivery](../experiments/editor/README.md#what-the-delivery-proof-establishes) and [queue fairness](../experiments/session/README.md#how-long-can-a-pending-key-wait) are properties of explicit models. Their connections to the clients and operating system rely on the implementation. Retain the [ready-flag controls](../experiments/editor/flag/README.md).

## Proof repair

Run the [model, oracle, clients and comparison](../experiments/repair/README.md#repeat-the-checks) separately from `tools/check.sh`. The [CI repair job](../.github/workflows/verification.yml) exercises the public CLI and one client. The published observations include both clients.

- **Schedule repair.** [Ten concrete edits](../tests/test_repair.py) cover altered lists, an empty region and a later reservation. The generic retention law determines the replacement and preserves the invariant. [Both clients](../experiments/sampling/README.md#editor-and-offline-checks) applied an edit to the list under the same route and goal. The trials below keep their original nine tasks.
- **Proved within the model.** An eligible evidence edit preserves every protected byte in order. Changed observations or retired offers block resolution. Transferring the original claim requires a fresh proof. See [statements, assumptions and replay](../experiments/repair/README.md#what-is-proved).
- **Measured.** Both clients agreed on [27 matched trials and one extra alternative](../experiments/repair/README.md#matched-tasks) each. The 21 successful final files per client verified and audited. Six retained the original refusals. The separate claim for a changed return has a different goal digest.
- **Measured.** Across [288 finite models](../experiments/repair/README.md#independent-finite-controls) the producer supplied 100 repairs. All 100 verified. Enumeration found no true case among the 188 abstentions. Seven injected bad replies were withheld. The real clients rejected late edits and recovered after cancellation and worker loss.
- **Measured.** [Lean reconstructed](../experiments/repair/Examples.lean) 141 concrete proposals from the repair tests, including ten schedule edits. It refused two changes to the protected context. For an [erased byte](../experiments/repair/README.md#a-missing-byte-in-two-formats), a recovered three-step proof audited using only the lock and its local inputs. Removing one more parity bit admitted a second answer. The producer offered no repair and the earlier packet failed under the weaker goal.
- **Open.** These tests cannot prove all proposed edits correct or measure an unfamiliar author's effort. Keep [the human and cross-project criteria](RESEARCH.md#authoring-and-repair) separate.

## Contract controls

The [case definitions](../tests/contract_cases.py) specify the expected reason and, where relevant, the precise token. The [suite](../tests/test_language.py) checks this table and the public parity sources. Each run includes **one** example row and all three common control rows. The last column means successful type checking with no proof approval.

| Group | Cases | Accepted | Rejected | Open | Invalid | Typed only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local contracts | 16 | 14 | 1 | 1 | 0 | 0 |
| Contracts with Qristal | 17 | 15 | 1 | 1 | 0 | 0 |
| Syntax and typing | 55 | 10 | 1 | 9 | 33 | 2 |
| Semantic edits | 42 | 0 | 39 | 3 | 0 | 0 |
| Execution edits | 30 | 3 | 17 | 1 | 8 | 1 |

- **Repair.** [An unfinished join](../contracts/paused.ent) retains five checked steps. Its sixth premise is missing at line 11, column 52. [Coverage](../contracts/covered.ent) and [exclusion](../contracts/exclude.ent) close the same root. [A later summary](../contracts/stale.ent) proves a different judgment. [The conflict](../contracts/conflict.ent) positively proves ambiguity under a separate exposure.
- **Identity and scope.** Vary a branch identifier, equation, right side, projection, offset, view, bias, epoch, witness, combination, order or output. Changing both the goal and one decoder still fails at the actual mathematical bridge when the decoded answer changes. The valid western witness `011` can replace `100`. Reversing certificate declarations preserves the expanded proof. A missing branch remains open.
- **Meaning.** The [reference check](../tests/Reference.lean) compares seven independently decoded goals against the types of four [observation theorems](../proofs/Observation.lean) and three [execution theorems](../tests/TraceReference.lean). Kernel conversion matches all seven intended pairs and distinguishes the other 42, including reversed branch order and a changed build label on identical bytes. Each proof is checked at the generated type.
- **Feasibility.** In the [gate](../contracts/gate.ent) the first branch supplies a witness and the second derives $0=1$. Exchanging branch order succeeds only with a matching goal. Omitting the refutation leaves an open slot. A zero combination, an incorrect row, a stale stamp, every branch empty and a claimed contradiction for a real competing answer all fail.
- **Handoff.** Six forged successes replace a witness, omit a branch, inject a host command, change an exposure, alter image bytes or substitute an invalid contradiction. The controls recompute the submitted digest. Fresh replay refuses all six. Another 21 packet controls change JSON structure, size, format, assumptions, dependencies, types, reported terms or source identity. Exact external goal, source and artifact comparisons are tested separately.
- **Isolation.** In `--individual` mode the contract CLI runs outside the checkout with an unrelated Lean environment, a decoy Python module and only a Python interpreter on the parent search path. Verification and audit use the selected Lean installation. A macOS run with network access denied audited recovery and a separately rebuilt product image. Tests do not provide a general sandbox.
- **New programs.** In addition to the table, [two assembler outputs](../experiments/execution/README.md#assemble-your-own-file) differ at a page boundary. Both verify and both fail with the other's byte. Eight binary edits check the reported location of a decoding or typing failure. A [standalone Rust crate](../experiments/status/README.md) supplies two more images. The first trace fails on the second image even with an updated digest and label. The revised trace verifies and audits.
- **Limits.** A valid trace reaches all three limits together with a 1,024-byte image, 128 operations and 16 events. Another operation or event fails, as do an uninstantiable segment and an invalid stack. A changed digest is rejected before execution. Even with a new matching digest an unsupported operation or trailing zero fails. A type-only run can accept the shape of an incorrect return. The [controls](../tests/test_language.py) exercise these separately from the counted matrix.

### Execution proofs

The contract suite compares each row with the actual kernel report. The statement count covers the dependencies of the expected proposition. The total includes the proof. Every row used only `propext` and `Quot.sound`.

| Contract | Steps | Statement declarations | Total declarations |
| --- | ---: | ---: | ---: |
| [product](../contracts/product.ent) | 7 | 2,272 | 2,496 |
| [repeat](../contracts/repeat.ent) | 11 | 2,276 | 2,638 |
| [accumulate](../contracts/accumulate.ent) | 11 | 2,277 | 2,657 |
| [session](../contracts/session.ent) | 1 | 2,269 | 2,402 |
| [neighbor](../contracts/neighbor.ent) | 1 | 2,269 | 2,402 |

The two traces share declarations but carry different data. No product or accumulator declaration occurs in either proof.

### Precision of the proof route

The [independent oracle](../tests/observation_oracle.py) enumerates every possible one-bit equation, projection, observation, their three constants and a proposed output. In 128 combinations exactly 44 goals have a nonempty set of solutions and one observed answer equal to the proposal. We supplied candidates for every case under both routes, making 256 fresh kernel decisions in addition to the source-level table.

| Proof route | True goals established | True goals missed | False goals accepted | False goals refused |
| --- | ---: | ---: | ---: | ---: |
| Require a fixed projection first | 40 | 4 | 0 | 84 |
| Factor the composed observation | 44 | 0 | 0 | 84 |

In all four missed cases the linear projection can vary while the view ignores it. The [two-bit counterexample](../proofs/Observation.lean) also exhibits a nonconstant view that identifies two possible words. These results establish neither general completeness nor a production recovery rate.

For two branches, the [same enumerator](../tests/observation_oracle.py) varies the one-bit equation, right side and observation bias independently on each side and tries both answers. The projection and the linear part of the view are identities. Of 128 goals, eight have the proposed answer with both branches feasible, and 16 have it with one branch empty. The checker accepts all 24. It refuses the other 104, including all eight empty unions. The [producer controls](../experiments/authoring/controls.py) also check a separate proposed proof for each of the 24 true goals.

The [multi-branch study](../experiments/authoring/README.md#generated-branch-combinations) independently enumerates 1,704 candidate assignments across 32 generated models. The checker accepts all 32 proofs and rejects 32 damaged proofs and 32 incorrect answers. Those counts are separate from the one-bit controls.

### A record with a partial checksum

Beyond the table, the [CRC32 case](../experiments/checksum/README.md) uses the public CLI with a new goal, source and two possible headers. On all 131,072 three-byte records in the domain the binary model reproduced the observed low 16 checksum bits from Python zlib and Go. At 16 bits two records remained and agreed on the flag. Verification and audit succeeded. At 15 bits, two additional records disagreed with the flag. The old bundle failed against the changed goal, and the resized proof failed on the second branch. A second contract proves sufficiency for [seven selected bits](../experiments/checksum/README.md#which-seven-bits-suffice) with 1,024 possible records. The study classifies all 65,536 subsets of checksum positions and supplies a counterexample for each necessary position. The default suite runs the zlib comparison. The Go comparison is optional. The correspondence between the model and running code is a finite measurement.

The [two-field study](../experiments/checksum/README.md#recover-two-fields) encodes header choice as an additional input bit. It compares all 131,072 checksums with this mapping. Across 16 single-bit losses, six pair proofs and 20 of 32 separate proofs succeed. Eight answers survive only in the separate checks. All 16 changed selections reject the prior packet. A [separate kernel check](../experiments/checksum/README.md#prove-that-the-other-answers-are-impossible) refutes every unique answer on the 12 ambiguous fields. It refuses 24 altered proofs. Use `python3 -ISB experiments/checksum/fields.py --audit-all` to issue and independently audit the 27 successful packets including the original.

## Same result through different proofs

Each row gives the file, the requested proposition, decision, applied rules, declarations reachable from the statement, total declarations traversed and logical axioms. The total includes the statement. For the open plan it includes the checked prefix and excludes the incomplete join. The suite checks the table against the reports. These counts measure neither runtime nor author effort.

| Plan | Goal | Decision | Rules | Statement | Total | Axioms |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [ambiguous](../examples/ambiguous.ent) | `Affine.Split` | Accepted | 2 | 445 | 536 | propext, Quot.sound |
| [bounded](../examples/bounded.ent) | `Bounded.Valid` | Accepted | 3 | 159 | 368 | propext |
| [bounded_direct](../examples/bounded_direct.ent) | `Bounded.Valid` | Accepted | 1 | 159 | 375 | propext |
| [conflict](../examples/conflict.ent) | `Reader.Ambiguous` | Accepted | 1 | 38 | 94 | None |
| [covered](../examples/covered.ent) | `Reader.GlobalBytes` | Accepted | 7 | 35 | 141 | None |
| [direct](../examples/direct.ent) | `Reader.GlobalBytes` | Accepted | 3 | 35 | 110 | None |
| [graph](../examples/graph.ent) | `Graph.Minimum` | Accepted | 3 | 153 | 1,650 | propext, Quot.sound |
| [hand](../examples/hand.ent) | `Reader.GlobalBytes` | Accepted | 1 | 35 | 46 | None |
| [inconsistent](../examples/inconsistent.ent) | `Affine.Empty` | Accepted | 2 | 442 | 528 | propext, Quot.sound |
| [layout](../examples/layout.ent) | `Layout.Agreement` | Accepted | 4 | 349 | 392 | propext |
| [loose](../examples/loose.ent) | `Reader.BoundsLimit` | Accepted | 6 | 40 | 154 | None |
| [net](../examples/net.ent) | `Graph.Minimum` | Accepted | 4 | 153 | 1,678 | propext, Quot.sound |
| [paused](../examples/paused.ent) | `Reader.GlobalBytes` | Open | 5 | 35 | 107 | None |
| [product](../examples/product.ent) | `Product.Contract` | Accepted | 7 | 2,272 | 2,496 | propext, Quot.sound |
| [protocol](../examples/protocol.ent) | `Publication.Release` | Accepted | 14 | 509 | 846 | propext, Quot.sound |
| [repair](../examples/repair.ent) | `Reader.GlobalBytes` | Accepted | 5 | 35 | 122 | None |
| [sensor](../examples/sensor.ent) | `Sensor.Status` | Accepted | 3 | 114 | 211 | None |
| [unique](../examples/unique.ent) | `Affine.Fixed` | Accepted | 2 | 451 | 540 | propext, Quot.sound |
| [upstream](../examples/upstream.ent) | `Reader.GlobalBytes` | Accepted | 7 | 35 | 159 | None |

The five completed reader routes share exactly the same statement dependency set. The two graph plans share another, as do the two bounded plans. The direct reader proof still has the smallest closure for that goal. A new [authoring study](RESEARCH.md#authoring-and-repair) must compare the work of making a change as well as the final proof.

## Failure controls

| Suite | Cases | Accepted | Rejected | Open | Invalid | Axiom checks | Replay roots | Reachable declarations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local | 97 | 22 | 41 | 17 | 17 | 158 | 141 | 3,584 |
| With Qristal | 102 | 25 | 42 | 18 | 17 | 176 | 159 | 3,750 |

The full suite adds three upstream successes, a changed graph and a missing net-flow check. Counts include whitespace variants and test-only registrations. The public files alone yield 18 approvals and one open plan. An accepted conflict is a proof that two distinct outputs are possible. The [four plan exit codes](REPLAY.md#read-a-report) describe the submitted derivation. A rejected derivation does not establish the negation of its goal.

- **Artifact.** Two isolated builds matched the [MIR and Wasm inventory](MEASUREMENTS.md#two-views-of-the-lookup). The command with `--artifact` accepted the rebuilt file and rejected separate low-bit changes at byte offsets 63 and 135. The original image matched even with an empty, unfinished or malformed plan. The first two plans stayed open and the third remained invalid. The original with the arithmetic premise removed left `contract.field` open. A changed image produced a rejection in all four cases. The [Lean controls](../tests/Product.lean) distinguish a malformed program, a different valid table, an invalid prestate, exhaustion and a trap. [Two header changes](TARGET.md#which-changes-matter) alter instantiation even though both files still decode successfully. The unedited instance supports memory growth. [Encoding proofs](../encoding/Octets.lean) check injectivity and indexing separately.
- **Arithmetic.** The [host probe](../experiments/wasm/check.mjs) agreed on 65,536 byte pairs. The wrong polynomial changed 63,232 results. Flipping the first exponent bit changed one, and restoration eliminated that difference. The [initializer study](../proofs/Initializer.lean) separately establishes the mathematical loop bound and checks the modeled writes. Neither fixture supplies a premise of the product theorem.
- **Certificates.** The [Python oracle](../tests/affine_oracle.py) and [Lean checks](../tests/Binary.lean) agreed on the acceptance bit of every one of 26,624 candidates across 512 systems. There were 266 unique, 78 ambiguous and 168 inconsistent systems. Tests also change the branch, column order, witness, factorization and output. Relabeling both inputs together still fails the independent index check. A single tight but unbalanced edge has a lowering shift.
- **Substitution.** Rebinding the input, changing a witness type, changing a law or level and binding a proof directly in a data slot all fail. A record with a valid proof field passes. Replacing that field with a forbidden dependency fails. Even an ignored parameter exposes its retained axiom. Replacing a helper, instruction or transition under its original name breaks its source digest. Schema 1 requires its original launcher.
- **Publication.** Removing closure, permission, either required branch law or coverage leaves an obligation. A static result fails at the publication goal. [Transition controls](../tests/Protocol.lean) refute three weaker guards. The [independent model](../tests/protocol_oracle.py) agrees with all 1,950 transitions and the exact 17 reachable states. An idle trace and a third pending job independently refute stronger goals.
- **Interpretation.** Both bounded routes fail when asked to prove that errors are impossible. A separate direct proof gives a counterexample. As in the reader split, dropping one branch leaves the join open.

### Kernel controls

The last three columns of the [suite table](#failure-controls) come from the [boundary tests](../tests/Kernel.lean). For each named declaration, we cross-checked transitive axiom sets against Lean's `collectAxioms`. We then excluded deliberately adversarial declarations and replayed the remaining roots and their dependencies in a fresh kernel, including the mathematical counterexamples. The kernel rejected a genuine proof of `Reader.Left` submitted at `Reader.GlobalBytes`.

Starting with a closure that passed replay, we changed one entry at a time while keeping the declared type of `Reader.left`.

| Change | Enforcement |
| --- | --- |
| Replace the proof of `Reader.left` with `Reader.right` | Kernel rejected the type mismatch |
| Replace the definition of `Reader.Left` with the body of `Reader.Right` | Kernel rejected the original proof |
| Remove `Reader.Left` | Kernel reported a missing constant |
| Replace `Reader.left` with an axiom of the same type | Raw kernel replay succeeded in isolation. The separate policy rejected the axiom |

The policy also blocked a proof hole, classical choice, unapproved axioms through aliases and opaque definitions, partial and unsafe declarations and native evaluation evidence. The batch environment includes [deliberately bad rules](../tests/Adversarial.lean). Its saved JSON is test output and has no authority to approve a plan.

### A policy change found during review

The [original partial-definition regression](VALIDATION-001.md#a-policy-change-found-during-review) remains covered. In this Lean revision the auditor checks both the opaque logical name and its compiler companion. A permitted ordinary opaque proof still passes.

## Compare with 0.8

### Reproduce eight migrations

[The migration test](../tests/upgrade.py) executes both installations. Review [0.8.0](https://github.com/yongsk0066/entalith/tree/9bae2a298100e87841dce753d14cc041df60980e) independently. With that Git object available locally, run

```sh
work=$(mktemp -d)
mkdir "$work/previous"
git archive 9bae2a298100e87841dce753d14cc041df60980e | tar -xf - -C "$work/previous"
python3 -ISBu tests/upgrade.py "$work/previous"
```

Both installations issued and audited six individual files and two projects, the board and the literal encoder. The test fixes all eight previous packet hashes. Each reviewer refused the other version's eight packets before replay. Reissuing preserves the compared judgments, changes the review and packet identities and also changes the proof and export identities in the projects. See the [compatibility matrix](../experiments/distribution/README.md#compatibility) and [previous upgrade](VALIDATION-080.md#compare-with-07).

### Compare every plan and contract report

Start with `$work` from the [migration check](#reproduce-eight-migrations). Use `q` from the [full run](#repeat-the-checks) for both installations. To reuse the full run's results, copy its `full.json` and `full.json.contracts.json` into `$work` and omit the two commands beginning with `python3 tests/`.

```sh
q=$(cd "$q" && pwd -P)
python3 tests/test_replay.py --qristal "$q" --report "$work/full.json"
python3 tests/test_language.py --qristal "$q" --report "$work/full.json.contracts.json"
(cd "$work/previous" && python3 tests/test_replay.py --qristal "$q" --report "$work/old.json")
(cd "$work/previous" && python3 tests/test_language.py --qristal "$q" --report "$work/old.json.contracts.json")
python3 -ISB tests/upgrade.py --reports "$work/old.json" "$work/full.json"
```

[The comparison](../tests/upgrade.py) checks all 102 plans and 144 contracts including JSON types. Each plan changes the base review. Every contract changes the review and input identities. Two import diagnostics, `no-import` and `solver-import`, now include `address` on line 2. Both remain `INVALID`. The test requires the exact messages and refuses any further drift.

### Fresh verification cost for the same contract

[The covered reader](../contracts/covered.ent) uses 58 local modules including `language.Main`, 62 after adding the modules required by `reader17`, in both versions. [The paired experiment](../experiments/maintenance/versions.py) uses separate working directories. It includes process startup, compilation, replay and packet creation with warm OS caches possible. All fields within each version must match. Between versions only the review, input and packet identities may change.

```sh
python3 -ISBu experiments/maintenance/versions.py "$work/previous" "$work/fresh.jsonl"
```

See the [cost comparison](../experiments/maintenance/COSTS.md) for all eight pairs, order effects and what this single-contract workload cannot measure.
