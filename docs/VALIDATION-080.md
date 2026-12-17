# Validation for 0.8.0

Historical record for the [0.8.0 release](https://github.com/yongsk0066/entalith/blob/9bae2a298100e87841dce753d14cc041df60980e/docs/VALIDATION.md). Use that revision for the [0.8.0 measurements](https://github.com/yongsk0066/entalith/tree/9bae2a298100e87841dce753d14cc041df60980e/experiments) and to repeat the checks below. Relative links follow the current tree.

2026-12-16 · Source release · Apple Silicon · Lean 4.36.0

**0.8 applications.** [Replay the three handoffs](../experiments/application/HANDOFF.md). Only the join and literal applications issue Entalith packets. The relative address and the links from measured bytes to the contracts use dedicated Lean studies outside the verifier lock. The [trial](../experiments/application/EFFORT.md) timed a separate AI author and recipient. The [new project profile](CODEBOOK.md) answers a stronger question about all encoder rows. See [migration from 0.7](#compare-with-07) before reissuing evidence.

**0.7 cross-file proof.** [Follow a single premise](PROJECTS.md) to two consumers, break it, recover one answer and audit fresh evidence. Compare the [project study](../experiments/projects/README.md) with the [caller proofs](../experiments/callers/README.md). See [migration from 0.6](VALIDATION-070.md#compare-with-06) for single-file evidence.

**0.6 repeated review.** [Review a sequence](SESSION.md) and issue a packet. The [cost study](../experiments/session/README.md) distinguishes compiling imports, checking a continuation, verifying a proof and delivering an editor reply. [Compare with 0.5](VALIDATION-060.md#compare-with-05) before reissuing any evidence.

**0.5 sampling.** [Decide a public byte](SAMPLING.md) under supplied alternatives and an independently selected executable. Check complete exploration, early stopping and direct exclusion at the same proposition. The [comparison](../experiments/sampling/README.md) measures how many confirmations are lost. See [migration from 0.4](VALIDATION-050.md#compare-with-04) for earlier evidence.

**0.4 proof repair.** Compare a split with exclusion and correct certificate evidence under an independently selected goal. [The repair study](../experiments/repair/README.md) checks the actual edited files in fresh processes. The editor and generator confer no approval.

**Continuity.** The [0.7 record](VALIDATION-070.md) covers project evidence and the first two caller certificates. The [0.6 record](VALIDATION-060.md) covers the original session study. The [0.5 record](VALIDATION-050.md) covers the original sampling study. The [0.4 record](VALIDATION-040.md) covers the first proof repair study. The [0.3 record](VALIDATION-030.md) covers analysis, editing, delivery and one corrected test identifier. [Compare the reports](VALIDATION-040.md#compare-with-03) before migrating evidence. The [0.2 release](VALIDATION-020.md) introduced execution contracts. The [0.1 record](VALIDATION-010.md) covers authored contracts and the first authoring study.

**Proved.** The [observation library](../library/binary/Observation.lean) composes evidence across branches with distinct input widths and output maps. The [direct reference](../proofs/Observation.lean) proves equivalence to the fixed affine example, then combines it with a second branch. The existing plan suite remains a regression control. See the [0.0.5 record](VALIDATION-005.md) and [0.0.1 record](VALIDATION-001.md) for previous measurements.

## Repeat the checks

Install the [pinned Lean](AUDIT.md#prepare-once). Run the local suite from this repository. Both the full suite and the separate three-way comparison require an [explicit Qristal checkout](../experiments/README.md#optional-qristal-studies) named `q` containing commit `32a1f7aeb52f8fdc4203a1220038c009104d770a`.

```sh
work=$(mktemp -d)
sh tools/check.sh --individual --report "$work/local.json"
sh tools/check.sh --qristal "$q" --individual --report "$work/full.json"
python3 -ISB tests/session_matrix.py --qristal "$q" --linked
```

The [review lock](../review/inputs.toml) has SHA-256 `4b623fd4a72630f4906178bfc7d2cda01887fd95b4706c665bb52f578499cb88`. It covers 133 local inputs, including 116 Lean modules. The [catalogue](../review/challenges.toml) contains 16 challenges. Four [data profiles](../review/profiles.toml) describe observations, Wasm, sampling and codebooks. Only observations and codebooks have project entry points. [The suite](../tests/test_replay.py) compares the locked module set with the tree, cross-checks imports with Lean's parser and enforces the [layer boundaries](ARCHITECTURE.md#repository-layout). The independently supplied lock and installed toolchain remain trusted.

[The runner](../tools/check.sh) builds the library, checks [Core controls](../tests/Core.lean), replays Core with `leanchecker --fresh` and runs the plan suite, contract suite, [sampling suite](../tests/test_sampling.py), [session controls](../tests/test_session.py), [project tests](../tests/test_projects.py), [encoder checks](../tests/test_codebook.py), [scheduler tests](../tests/test_scheduler.py), paired authoring experiments, [checksum study](../experiments/checksum/README.md) and [join and checkpoint controls](../experiments/execution/README.md). The two JSON reports for the full run are `full.json` and `full.json.contracts.json`. The launcher compiles the remaining reviewed modules on demand. The suite replays the relevant declarations in fresh kernels and checks the CLI in separate processes. The local plan suite checks 16 public plans and the full run checks 19. Both add five `--artifact` invocations using real files, including the text output for a match and a mismatch. We also extracted [Core alone](CORE.md#build-and-check) from the committed tree, built it and repeated its checks. The Core sources are identical to the 0.0.1 baseline. No adjacent application tree or extra Lake package is needed.

The full run used a fresh local clone and Git objects from the public upstream revision. The individual processes ran from outside the checkout with deliberately unrelated Lean paths. The local run used Python 3.11.17 and the full run used 3.15.3. We compare all 97 shared plan reports and 143 shared contract reports across the two runs. This is a single-host result. The [CI jobs](../.github/workflows/verification.yml) check the same source on Ubuntu. Independent user reproduction remains open.

The [sampling build and study](../experiments/sampling/README.md#repeat-the-checks) add the Rust rebuild, an engine comparison, a second export and the precision comparison. The local shell suite uses the literal example and skips the two engine-backed tests. The CI sampling job also supplies the rebuilt bytes. Sampling reports are separate from the two earlier JSON matrices.

Run the [editor checks](../experiments/editor/README.md#repeat-the-checks) separately. They use a prepared installation for navigation and a fresh verifier for each explicit review. A release checkout and the CLI alone suffice to audit packets.

Repeat the [project measurements](../experiments/projects/README.md#repeat-the-checks), [session and history checks](../experiments/session/README.md#repeat-the-checks) and [caller checks](../experiments/callers/README.md#repeat-the-checks) separately. CI includes fresh differential verification, the strict prefix experiment, an independent goal decoder, the seven-bit example, the pinned caller tests, a short four-arm interactive run and one round through all the measurement paths. CI checks the results of each path. The published latency comparisons use the longer local trials. Other work was running on the desktop. The project and session comparisons use rotated order, paired runs and all measured rounds. The five paired editor trials used two clients in the Ubuntu container. Separate macOS and Ubuntu runs checked cross-host agreement. See [the project measurement conditions](../experiments/projects/README.md#time-the-edit-sequence).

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
| S21 · partial | [Share projection evidence](#project-controls), compare isolated replay with shared terms and [reuse compilation](#session-controls) | Two profiles use the module table. Cross-request proposals apply only to observations. Full traversal still costs work |
| S22 · partial | [Three application handoffs](#application-controls) linked to concrete recorded inputs and returns | Only two use Entalith packets. Execution and collection still rely on measurements. Independent installation remains open |
| S23 · unmet | [Twelve independent AI decisions](../experiments/application/EFFORT.md) under the [fixed protocol](../experiments/projects/AUTHORING.md) | Higher median change time in both domains. Human effort untested |
| S24 · partial | [Reissue earlier packets](#compare-with-07) and [exchange two formats](#session-controls) with an offline recipient | Experimental grammar and formats. The [independent installation and upgrade study](ROADMAP.md#09--rehearse-independent-distribution-and-upgrades) remains open |
| S25 | [Bind every decoded request](AUDIT.md#identify-a-submission) and [reverse the two event cases](VALIDATION-030.md#compare-with-02) | The installed tools, lock and hash function remain trusted |
| S26 | [Compare assembly to strict reports](#analysis-and-replay) and inspect four public examples | No proof approval by analysis |
| S27 | [Two clients](#editor-controls) exercise syntax, recovery, diagnostics, navigation and review during edits | Full document updates on local desktop clients |
| S28 | [Prove the delivery invariant](../experiments/editor/README.md#what-the-delivery-proof-establishes) and hold real approvals past four invalidations | Assumes observed changes. Host scheduling and arbitrary filesystem races remain open. S19 covers a separate controller |
| S29 | [Select and audit a proof repair](#proof-repair) with both clients under one independent goal | Bounded search, explicit selection and saved local files |

## Application controls

Use the [release packets and numeric capture](../experiments/application/HANDOFF.md) for recipient replay. The [source comparison](../experiments/application/README.md#compare-the-two-routes), [literal build](../experiments/application/registry/README.md#rebuild-and-compare) and [caller build](../experiments/callers/README.md#repeat-the-checks) reproduce the results separately.

| Application | Checked result | Counterexample |
| --- | --- | --- |
| Interrupted join | [Two selected 44-byte results](../experiments/callers/README.md#prove-the-selected-join) satisfy the chart equations. The [first hit](../experiments/application/README.md#follow-the-hit-to-the-returned-bits) determines suffix 1 even after rotation. | A clipped miss permits a solution. Dropping one bit admits suffixes 1 and 5. |
| Relative address | [Six axis runs](../experiments/callers/README.md#trace-the-chart-through-graph-reduction) bind row occurrences, reduced networks and erasure indices. Reversing rows preserves the 24 fixed vertices out of 25. Raising one weight makes all 25 stable at excess five. | Vertex 3 can move in the first two runs. A different budget can change the conclusion. |
| Rust byte literals | [Syn](../experiments/application/registry/README.md) yields a masked observation that fixes the original bank at `010`. Reversal leaves the bank recoverable. | After folding case, 66 and 98 return identical records and belong to different banks. |

- **Measured.** The [selection](../experiments/application/SELECTION.md) fixed the population order, exclusions and tie breaking. The author independently reached the first eligible crate among 18,219 candidates. [35 commitments](../experiments/application/COMMITMENTS.sha256) cover 33 submitted study inputs and two external archives. Rechecking the external hashes needs the original bytes. The registry dump rotates.
- **Measured.** [Twelve rounds](../experiments/application/EFFORT.md) on the earlier release yielded eight positive submissions and four disagreements with 36 recorded attempts. Eight attempts tested stale evidence. The recipient reproduced each decision. The original [four packets](../experiments/application/baseline.json) and the [reissued ones](../experiments/application/comparison.json) differ in review and packet identity. No human time was recorded.
- **Proved for these data.** [The numeric transfer](../experiments/application/README.md#from-a-finite-table-to-the-contract) gives an equivalence for each candidate answer over the recorded rows. For each domain it checks two positive Entalith submissions and both counterexample pairs, including the pair from the direct path. The join and literal checks cover three tables of 4,096 and 256 rows respectively. Their closures contain 2,439 and 2,304 declarations. [Three additional correspondences](../experiments/application/Literal.lean) use 2,114. The only reported axioms were `propext` and `Quot.sound`.
- **Measured.** The [literal wrappers](../experiments/application/registry/README.md#rebuild-and-compare) agreed on 6,144 native and Wasm returns on each of two arm64 systems. All three Wasm images exceeded the 16,384-byte limit. The verifier refused them before instruction checking. The domain proof requires no unsupported execution rule. It assumes the supplied table is the intended one.
- **Proved on the supplied tables.** [Moving the missing bit](../experiments/application/registry/README.md#which-bit-can-the-archive-lose) through all 56 positions of one token and checking three intact controls gave 110 recoveries and 61 conflicts. All 171 opposite submissions failed. This generated exercise followed the participant trial.
- **Proved on the supplied tables.** For the [same fixed layout](../experiments/application/registry/README.md#how-many-bits-must-an-archive-keep) and a known original or reversing writer, 17 copied token positions suffice for every input. A [separate kernel proof](../experiments/application/Archive.lean) rules out a smaller selection. A single reader for both writers without a version, or for the folding writer alone, cannot recover the bank from the full token. The language checked 338 correct and 338 incorrect submissions over 169 reachable values per writer. All 24 successful packets passed isolated replay.
- **Proved and challenged.** The [cut reduction](https://github.com/yongsk0066/entalith/blob/9bae2a298100e87841dce753d14cc041df60980e/experiments/callers/Reduction.lean) preserves costs up to a threshold. The [chart receipt](../experiments/callers/SeamTrace.lean) checks both orders including two identical rows with different identities. All 5,939 single-number changes and 21 structural changes failed. The inequality and receipt proofs do not establish general Rust correctness.

## Project controls

- **Proved.** [Codebook certification](CODEBOOK.md) establishes the value and spelling at each byte, transfers every masked filter and lets a reader prove a common result or refute all such results. [Tests](../tests/test_codebook.py) also exercise a separate encoding at all seven widths, malformed tables, changed goals and false claims. For seven combinations of mask and projection, both the recovery and conflict routes agreed with enumeration of the 256 possible inputs. All seven false claims failed without a packet. There are no Core edits.
- **Proved.** The [table inverse](../experiments/projects/TableReadback.lean) recovers the entire table and query from the actual provider and reader propositions. [The certificate equivalence](../experiments/projects/Decisions.lean) shows that a typed contract holds exactly when its checks pass for some witnesses within the source bounds. We replayed five and three roots over 972 and 732 declarations respectively, with `propext` alone. Shifting the epoch in the translator let all seven altered propositions pass while the two inverse proofs at the translation interfaces failed. The earlier packet was refused.
- **Measured.** [Explicit permission](../experiments/projects/SCOPE.md) required two edits against six ordered list edits over seven layouts. A dormant name was still permitted in one layout. All fourteen audits and seven refusal cases had the expected outcomes. No timing result follows from this count.
- **Proved.** [A fixed projection determines each requested view](../experiments/projects/Fork.lean) exactly when the specified map gives the required bits. On the board model four feasible words give one projection. A changed coefficient makes the alarm ambiguous but preserves a provable service bit. The [independent study](../experiments/projects/README.md#repair-one-consumer) checks thirteen theorem roots and rejects twelve mismatched applications. A [converse](../experiments/projects/README.md#when-do-the-answers-recover-the-shared-fact) reconstructs the shared value from a nonempty family of single-branch contracts whose views distinguish all projection values. Enumeration supplies a separate test for inference on 512 small and 96 constructed wide systems.
- **Measured.** [31 comparisons](../experiments/projects/changes.json) visit 124 modules, including 71 unaffected visits. No missing or excess invalidation. All 11 successful projects pass separate replay. All 30 changed handoffs reject the old packet given the new sources or goals. The original emits a 325,014-byte packet. Two uses of a proved expression and 4,770 fewer declaration replays leave all four dependency inspections in place. [The paired study](../experiments/projects/README.md#time-the-edit-sequence) includes capture, compilation and transfer. For seven requests the public session beat separate processes in all five pairs with a median ratio of 3.930×. With compiler reuse held fixed, sharing declarations and terms beat separate kernels in all five pairs at a median ratio of 1.211×. [Adding term references](../experiments/projects/README.md#what-paid-for-itself) to declaration sharing saved a paired median of 0.393 s across successive requests and 0.122 s in the batch. Both met the four-win rule. An earlier packet shortened two of five sessions.
- **Proved.** [Six readback theorems](../experiments/projects/README.md#check-the-translation-itself) recover the exact fields of an observation contract and of requested and supplied raw projections. The proof covers arbitrary typed inputs. A separate kernel replays 1,014 declarations with `propext`. A [control](../experiments/projects/reviews.py) shifts the branch identifier on both sides after decoding. The readable goals and dependency names stay fixed. The expression identifiers change and three inverse proofs fail.
- **Exercised.** [Projection groups](PROJECTS.md#export-only-the-projections) prove facts from different epochs under the same independent selection. The [suite](../tests/test_projects.py) checks single and eight-way groups, a refused ninth branch, mandatory publication, source locations, exact type associations and atomic failure. [A direct test](../tests/Graph.lean) uses the table without an observation profile.
- **Measured.** [Twelve changed observation reviews](../experiments/projects/reviews.json) refuse the old packet. Changed definitions with the same names, a hidden axiom and a stricter policy test independent checking of reused calculations. The [aggregate and isolated observation drivers](../experiments/projects/README.md#measure-the-entry-points) agree on 63 reports and ten eligible packets. Three other groups compare 25 ordinary submissions with cold reconstruction. An isolated codebook entry loads 18 imports. Rewriting its table check rebuilt four imports for that entry and zero in the three earlier drivers.
- **Proved at captured values.** [Two callers](../experiments/callers/README.md) supply actual Rust returns. The graph case establishes minimum cost and both cut directions for the marked vertices. The join case verifies two different returned payloads and refutes absence on a clipped miss. Two [separate builds](../experiments/callers/README.md#compare-captures-across-hosts) on macOS and Ubuntu arm64 gave the same 93 address numbers and 15,138 likelihood bit patterns. Each host replayed the other capture and refused all 13 changed bindings. The Linux container ran with the network disabled. These tests trust the instrumentation, compiler and supplied geometry.
- **Open.** There is no general proof of the incremental algorithm or production caller execution. Neither throughput on these fixtures nor successful kernel replay establishes a saving for an outside maintainer.

## Session controls

The [source and session comparison](../tests/session_matrix.py) checks 87 ordinary plans, 15 plans under a distinct test review, 144 contracts and 90 sampling cases with the approved upstream modules. It compares the entire canonical report, including refusals and incomplete results, between source-built batches and one request per fresh session child. All 336 matched. For every eligible approval the packet bytes matched too, 28 contract and 18 sampling packets. We also kept the reference batches fixed and reversed the requests within each session family on macOS. All 336 reports and 46 eligible packets matched again. The [fifteen-edit study](../experiments/session/README.md#successive-reviews) also compares actual CLI builds one at a time, in order and in reverse.

- **Measured.** For 15 successive requests, 63 compilations and 786 restores cover 849 import uses. The [five paired runs](../experiments/session/README.md#successive-reviews) include preparation and ten packets per run. Total medians were 188.05 seconds for separate commands, 34.26 seconds in a session and 30.74 seconds for an experimental native driver. The first session reply was slower than a fresh command in one of five pairs. By the second reply all five sessions were ahead. The native path was slower on the first reply in every pair.
- **Proved.** In the [cut study](../experiments/session/README.md#what-can-cross-a-pause), any strict run can be split at any event. A final interactive state cannot recognize strict success when a refused step can be inserted without changing it. Fresh kernel replay checked 11 roots over 3,096 declarations under the two permitted axioms. All nine mismatched prefix applications failed at the type check. In the [timed control](../experiments/session/README.md#cost-of-checking-a-continuation), continuations reduced total time in one of five pairs at 10 events, two at 64 and two at 124. Stored checkpoints remain disabled.
- **Measured.** [Thirteen submissions](../experiments/session/changes.json) include twelve changes of input. The old packet failed on all twelve. A previously safe narrowing becomes invalid at a band that admits a rival. The separate conflict claim then succeeds. The [independent observation decoder](../experiments/session/README.md#independent-goal-bytes) matched 110 canonical targets and 161 refusals. In a separate exhaustive test, both implementations agreed on all 47,175 single-byte substitutions of one canonical goal. The 48 accepted edits mapped to 41 distinct goal digests.
- **Measured.** The [five-layout example](../experiments/session/README.md#five-layouts-one-answer) proves a fixed seven-bit observation at the source limits. Independent enumeration covers 327,680 solutions. A one-bit projection edit admits two distinct answers. Only the original proof issued a packet, and it failed under the altered goal.
- **Measured.** [Rebuild a standalone status-byte crate](../experiments/status/README.md#review-an-in-place-rebuild) at the same paths. Changing the executable alone fails the image binding. Selecting the new image while retaining the expected events fails at line 13. Revising the claim and then restoring the original selects two distinct approvals. All five reports and three packets match fresh runs.
- **Transferred.** A macOS session issued five single-file packets and five project packets. Each recipient used the lock, its 133 local inputs, the toolchain and the supplied data. On macOS with Python 3.11 and on Ubuntu 24.04 arm64 with Python 3.12, all fifteen audits succeeded per recipient. Five covered the standalone heartbeat, reader, early stop, neighbor and five-layout decoder. The other ten covered the board, [grouped projections](PROJECTS.md#export-only-the-projections), repaired service, [helper split](PROJECTS.md#allow-a-helper-to-move) and [literal encoder](CODEBOOK.md), each with embedded and independently supplied sources. Both recipients rejected the decoder under the changed question. Networking was disabled in the Linux container. Its own decoder and board packets matched byte for byte and passed fresh macOS audits. Both systems shared a physical machine.
- **Open.** No verifier consumes a stored checkpoint. A new process rebuilds imports. The independent recipient rechecks the proof. [Cross-application reuse and maintenance by another author](ROADMAP.md#10--demonstrate-reuse-and-maintenance) need further evidence.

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

[The protocol tests](../tests/test_lsp.py) use a disposable working directory and the installed server. The [Ubuntu job](../.github/workflows/verification.yml) builds a native analyzer and requires an executable. For each contract, including all 90 [sampling controls](#sampling-controls), we compared the full native and interpreted analysis responses both with and without the independent request. We also compared previews for all 19 plans and the 21 source files from the five project directories, opened in isolation. The full, compact and interpreted responses agreed on 506 requests locally and on 508 with the approved upstream modules installed. Both use the same Lean source and imports. This comparison checks the two execution paths and cannot detect a shared error in the language rules.

The navigation adapter visited 36,121 indexed tokens in 274 inputs with upstream sources installed. The default installation covered 36,058 tokens in 273 inputs. These totals include 234 or 233 contract cases respectively, 19 plans and 21 project files. It exercises symbols, diagnostics, range bounds, hover, definitions and completions. Specific expectations check the two references to `call`, branches with different specializations and recovery across malformed lines. The table and filter names resolve in their own file. A provider or export remains unresolved even if it has the same spelling as a local declaration. In affine, Wasm, sampling and codebook contracts, the editor stops suggesting data declarations at the first proof step and offers no trailing declaration after the conclusion. Visiting each token is a coverage count. It cannot establish that every offered completion is useful.

[Four additional Lean roots](../experiments/session/README.md#how-long-can-a-pending-key-wait) bound the number of other jobs dispatched ahead of a continuously pending key by 160 under the queue model. [Lean](../experiments/session/Observe.lean) checked the observed pending lists and wait counts of 13,725 initial keys across 2,372 [Python runs](../experiments/session/observe.py). The longest wait reached the bound. This assumes the worker makes progress. The model sets no wall-clock deadline.

[Two additional runs](../experiments/session/README.md#two-open-buffers) confirmed that a repair preview could complete during verification of a different document. Cancelling a preview after the analyzer received the query left the other document's delivered approval available. A save disagreement blocked review until synchronization recovered. Both packets passed an audit after shutdown. [The 32-document test](../experiments/session/README.md#foreground-and-background) checks foreground latency and service of all other documents separately.

VS Code and Neovim completed [five paired trials](../experiments/editor/README.md#client-measurements). The [two-client test](../experiments/editor/README.md#how-the-clients-are-tested) compares 16 reports per session with 15 distinct fresh CLI references. All 160 comparisons agreed, including 20 audits after shutdown. The clients discarded 40 delayed approvals. None produced an output packet. All ten fresh retries succeeded.

A separate [warm stdio measurement](../experiments/editor/README.md#warm-server-timings) checks 500 replacements at each of four sizes. The [delivery proof](../experiments/editor/README.md#what-the-delivery-proof-establishes) is supplemented by 22,620 matched transitions across 20,736 histories of length four. Neither test establishes a productivity gain or a refinement theorem for an application scheduler.

The [0.3 prompt tests](VALIDATION-030.md#editor-controls) covered CRLF without a final newline. The [0.4 client checks](../experiments/repair/guards.py) apply a repair and save the same line ending convention in both clients. The edited copy has SHA-256 `b3e88b70039252fa21170960bb43b032bf31075731c649c8224c31c069d13578`. The LF version has different bytes.

A separate [ready flag](../experiments/editor/flag/README.md) uses two 73-byte programs assembled outside the checker. The production server withdraws approval after replacing the local image. Each of Node and Bun observes 256 inputs per implementation. With input 42 the marker-first version leaves 1 after the trap, contradicting line 9. A separate packet establishes this counterexample. The payload-first version satisfies the original observations. A fresh Python 3.11 process with network access denied audited both accepted packets against their respective sources, goals and image files. Each proof has one step, 2,269 statement declarations and 2,402 total declarations.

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

## Compare with 0.7

Keep the old review available when checking an old decision. Use the current installation for a new decision on the same question. A new approval requires fresh verification under the intended review.

### Reproduce seven migrations

[The migration test](../tests/upgrade.py) **executes both installations**. Review [0.7.0](https://github.com/yongsk0066/entalith/tree/d1d3dd594c54c5cab27b43c8ef2a2e00cce81e01) separately and extract the trusted tree. The workflow uses the same full commit. With this object available locally, run

```sh
work=$(mktemp -d)
mkdir "$work/previous"
git archive d1d3dd594c54c5cab27b43c8ef2a2e00cce81e01 | tar -xf - -C "$work/previous"
python3 -ISBu tests/upgrade.py "$work/previous"
```

Each installation issues and independently audits the six single-file examples and the four-module [board](PROJECTS.md). The test pins the seven packets produced by the earlier release. It requires both auditors to refuse all seven packets from the other review. All 14 cross-review refusals must occur before replay.

For the reader, checksum, boundary trace, product, session and sampled byte, compare every field. Only the review, replay input and bundle identities should change. For the board, require the same selected questions, project identity, statements, proof steps, imported edges, dependencies, assumptions and interpretation. After checking both original packets, the test renames `branch` to `subject` in the old report's two import edges for comparison. Both consumers must still name `pair` with the same provider, export, label and source span. Changing a reviewed host file changes the recorded environment, every proof identity and the exported proof identity. Recomputing the same result still needs a fresh packet.

See the [older comparison](VALIDATION-070.md#compare-with-06) for the introduction of project packets.

### Compare every plan and contract report

Start with `$work` from the [migration check](#reproduce-seven-migrations). Use `q` from the [full run](#repeat-the-checks) for both installations. To reuse the full run's results, copy its `full.json` and `full.json.contracts.json` into `$work` and omit the two commands beginning with `python3 tests/`.

```sh
q=$(cd "$q" && pwd -P)
python3 tests/test_replay.py --qristal "$q" --report "$work/full.json"
python3 tests/test_language.py --qristal "$q" --report "$work/full.json.contracts.json"
(cd "$work/previous" && python3 tests/test_replay.py --qristal "$q" --report "$work/old.json")
(cd "$work/previous" && python3 tests/test_language.py --qristal "$q" --report "$work/old.json.contracts.json")
python3 -ISB tests/upgrade.py --reports "$work/old.json" "$work/full.json"
```

[The comparison](../tests/upgrade.py) checks all 102 plans and 144 contracts, including JSON types. The base review identity changes for each plan. The review and input identities change for each contract. Two invalid imports, `no-import` and `solver-import`, also list `codebook` among the alternatives on line 2. Both are still `INVALID`. The test requires the exact old and new diagnostics and rejects any other difference. The [upstream job](../.github/workflows/verification.yml) runs this check on both versions.

### Fresh verification cost for the same contract

[The covered reader](../contracts/covered.ent) selects the same proof in both releases. Counting local modules reachable from `language.Main` including the driver gives 53 in 0.7 and 58 in 0.8. Adding `proofs.Recovery` brings the totals to 57 and 62. The [session](SESSION.md) now compiles 61 imports and runs the entry point from source. This registered contract uses the aggregate entry point. [The codebook verifier](../experiments/projects/README.md#measure-the-entry-points) has a separate build.

**Measured.** We verified `reader17` in eight pairs on one Apple M2 Max with macOS 27.3, Python 3.15.3 and Lean 4.36.0. Each trial used a fresh directory and wrote a new packet. Elapsed time includes process startup, module compilation, replay and packet creation. OS caches remained available. The last column records the host's one-minute load average just before each pair. Other activity and order effects limit the comparison. All 16 runs succeeded. Packets were repeatable within each version. Across versions only the review, input and bundle digests changed in the reports.

The median times were **12.70 s on 0.7.0** and **13.41 s on 0.8.0**. The median within-pair ratio was 1.062. The newer version took longer in six of eight pairs. The ratio medians were 1.102 when 0.7 went first and 1.017 when 0.8 went first.

| First version | 0.7.0 s | 0.8.0 s | Ratio | Load at start |
| --- | ---: | ---: | ---: | ---: |
| 0.7.0 | 12.7435 | 13.4954 | 1.059 | 23.84 |
| 0.8.0 | 11.7399 | 13.0009 | 1.107 | 20.36 |
| 0.8.0 | 11.6798 | 12.2204 | 1.046 | 21.08 |
| 0.7.0 | 11.9071 | 12.6769 | 1.065 | 20.00 |
| 0.7.0 | 12.6633 | 14.4245 | 1.139 | 21.19 |
| 0.8.0 | 14.4880 | 14.2684 | 0.985 | 22.11 |
| 0.8.0 | 13.4992 | 13.3319 | 0.988 | 22.13 |
| 0.7.0 | 15.4404 | 24.9440 | 1.616 | 21.32 |

The final pair had the largest difference. Keeping all eight pairs gives the result above. As a sensitivity check, omit each pair in turn and take the median of the other seven ratios. The medians range from 1.059 to 1.065. This comparison measures one fresh contract under the recorded load. It cannot isolate the cost of any one imported module.

Use `work/previous` from [the migration check](#reproduce-seven-migrations). Each line gives the index of the version run first (0 for 0.7.0), elapsed seconds for 0.7.0 and 0.8.0, their ratio (0.8.0 divided by 0.7.0) and the load average.

```sh
python3 -ISB - "$work/previous" <<'PY'
import json, os, statistics, subprocess, sys, tempfile, time
from pathlib import Path

roots = [Path(sys.argv[1]).resolve(), Path.cwd()]
source = Path("contracts/covered.ent")
assert (roots[0]/source).read_bytes() == (roots[1]/source).read_bytes()
pairs, reports, packets = [], {}, {}
for first in (0, 1, 1, 0)*2:
    load = os.getloadavg()[0]
    elapsed = [0, 0]
    for k in (first, 1-first):
        root = roots[k]
        with tempfile.TemporaryDirectory() as directory:
            packet = Path(directory)/"reader.vproof"
            cmd = [sys.executable, "-ISB", root/"bin/entalith", "verify", root/source,
                   "--json", "--expect", "reader17", "--bundle", packet]
            start = time.perf_counter()
            raw = subprocess.check_output(cmd, cwd=directory, stdin=subprocess.DEVNULL)
            elapsed[k] = round(time.perf_counter() - start, 4)
            row = json.loads(raw)
            assert row["approved"] and row["status"] == "ACCEPTED"
            assert packets.setdefault(k, packet.read_bytes()) == packet.read_bytes()
            assert reports.setdefault(k, row) == row
    a, b = reports[0], reports[1]
    assert a.keys() == b.keys()
    assert {key for key in a if a[key] != b[key]} == {"review_sha256", "inputs_sha256", "bundle_sha256"}
    pairs.append([*elapsed, elapsed[1]/elapsed[0]])
    print(first, *pairs[-1], load, flush=True)
print("Medians", *map(statistics.median, zip(*pairs)))
PY
```
