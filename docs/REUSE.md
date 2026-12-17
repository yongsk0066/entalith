# What survives a change?

A reviewer accepts a byte from [ten events](../contracts/sampling/early.ent). After seven events the queue was paused. Another author resumes twice and continues with the same work. Could a saved queue establish that the new history is valid?

**Proved in a separate [Lean study](../experiments/sampling/Continuation.lean).** No. The mathematical [interactive controller](../library/search/Machine.lean) can ignore the second resume and reach exactly the same final state. Strict replay refuses that event. The [actual inspector](../language/SamplingReport.lean) stops there too, with three credits left. Even when the final proposition is true, the selected proof route can fail.

**Implemented in [0.7](ROADMAP.md#07--explain-and-reuse-a-proof-across-files).** [A producer and two consumers](PROJECTS.md) share a checked proof at the exact projection type. A [project handoff](PROJECTS.md#hand-off-a-project) records the evidence graph. A new verification can propose calculation steps from that handoff. A recipient reconstructs the proof without them. [Review sessions](SESSION.md) can additionally retain compiler products. Stored search checkpoints remain experimental.

**Exercised in [0.8](ROADMAP.md#08--let-an-independent-author-test-the-language).** An [encoder proof](CODEBOOK.md) can supply its table guarantee to different readers in the same graph. The readers prove their own masked observations. No recipe crosses requests for this profile. Moving a helper under an unchanged [read scope](PROJECTS.md#allow-a-helper-to-move) can preserve the questions. The reviewer still checks a fresh graph.

**Available in [0.9](CHANGE.md).** Use an old proof as an explicit premise under a new selection, or propose a witness and equations for a fresh certificate. The first route reconstructs the old proof and checks a map. The second can discard the old proof once the new data is saved. Neither requires trust in the proposal or a persistent cache.

## A proof that can travel

**Extend a history.** For any search space, limit, starting state and split, `replayAppend` preserves the first refusal or starts the suffix at the exact state reached. `EvidenceAt` keeps that state visible in the type. `resolveAt` uses the proved equality to check publication at that state. A final computation from event zero would need to inspect the original prefix.

In `fromPause` the prefix is an arbitrary variable. Given a proof that it reached the specified state in this scene, three further events establish a unique byte with one candidate pending. `reached` proves the seven-event prefix once in the example. A real checkpoint must still justify the exact ordered prefix, screen, epoch, budget and full state. Rechecking the saved theorem costs work. The study establishes no timing improvement.

**Change a question.** `transferScene` uses the proof connecting the program to its exact returns. For a fixed image, epoch and ordered population, it transports any proved answer if the new band is valid and the two membership tests agree at the return of every listed world. This finite check can run by reduction. Agreement elsewhere is unnecessary. The reference worlds return 20, 20 and 24.

| Change from `[20,20]` | Claim about the unique byte `00` | Reason |
| --- | --- | --- |
| `[19,21]` | Proved | The set of even returns stays fixed |
| `[20,22]` | Proved | The bands disagree at 22, which no listed world returns |
| `[20,24]` | Refuted | A rival returning 24 yields byte `11` |
| `[19,19]` | Refuted | No world supplies a witness |

The new question retains its own endpoints and identity. The theorem transfers no screen decision, schedule, resource policy or approval. A failed transport test calls for a new argument. The two refutations above have separate proofs.

With the [pinned tools](VALIDATION.md#repeat-the-checks), run these from the repository root.

```sh
python3 -ISB tests/test_sampling.py Sampling.test_target Sampling.test_duplicate_resume Sampling.test_changed_bands
python3 -B tests/test_language.py LanguageTests.test_changed_population
```

The [test driver](../tests/SamplingReplay.lean) replays 14 study roots and dependencies in a fresh Lean 4.36.0 kernel allowing only `propext` and `Quot.sound`. It checks the resumed term against the translated original goal, two terms against changed goals and two against negated goals. The [contract tests](../tests/test_sampling.py) also run both authored routes on all four edits and check the duplicate resume.

Two [additional roots](../library/search/Retention.lean) prove uniqueness of the survivor list after a retention error and safety of finishing that reservation. [The edit](REPAIR.md#repair-one-narrowing-step) changes only the relevant field. Verification still needs the prior prefix, remaining events and selected question.

[The all-splits proof](../experiments/session/Cuts.lean) covers successful execution and the first refusal. It also shows why a state-only shortcut fails for any controller history with an insertable refusal. [The cost comparison](../experiments/session/README.md#cost-of-checking-a-continuation) distinguishes final-term checking from rechecking the prefix and its dependencies. The verifier still reconstructs the complete proof.

## Where meaning lives

| Owner | May produce | Must leave to another component |
| --- | --- | --- |
| Reviewer and trusted launcher | Independent goal, source and image snapshots, selected review, approved imports, policy, toolchain and resource limits | The project cannot nominate trusted code, override the goal or install tools |
| Lean language and domain libraries | Strict source elaboration, closed judgment, obligations and proof recipe. Separate recovery data and context-sensitive completion candidates | A partial parse, suggested witness or derived UI summary cannot supply a premise |
| Verifier and auditor | Reconstruct the term against the independent goal, check the transitive policy and replay in a fresh kernel. Compare the full packet on audit | No editor state, old verdict, producer or network service is required |
| Editor host and producers | Scheduling, document lifetimes, request framing, file observation, presentation and optional edits | Neither sets proof meaning nor certifies the selected files to an independent reviewer |

The [host](../tools/goals.py) selects roots and interprets the independent files. For an observation request, [Lean](../language/ObservationGoal.lean) reads the selected goal text again, separately from the [source parser](../language/Affine.lean). It constructs the expected judgment even when the submission contains no proof. The [launcher](../tools/evidence.py) compares the echoed request, canonical goal bytes and decoded model. An external file supplies its original text. In-memory goals have canonical bytes. The host still controls acquisition, selection, digest and output. A compromised launcher could substitute inputs or misreport a result.

The [decoder study](../experiments/session/README.md#independent-goal-bytes) compares duplicate keys, defaults, types, bit order, bounds, malformed encodings and trailing data. It covers 271 directed cases and every single-byte substitution of a separate 185-byte goal. Four independent [Lean references](../tests/Reference.lean) also check the type constructed from the raw observation bytes. These finite comparisons keep the earlier decoder as a cross-check. Equivalent coverage of every interpretation remains open.

[Readback](../experiments/projects/Readback.lean) proves a left inverse for the actual expression constructors. Reading a contract type recovers its input expectation, including all branches in order. Reading a requested or exported projection recovers the source and value. This proof starts with typed data. Bytes, the selection process, the comparison implementation and the compiler remain separate obligations.

The [approved profiles](../review/profiles.toml) give the observation verifier and project verifier separate entry points. [Selection](../tools/profiles.py) requires a known name and schema. The drivers expose their library and judgment so the launcher can reject a mismatch even between two approved components. Neither one imports the execution or sampling interpretation. [A build study](../experiments/projects/README.md) compares staged sources, loaded modules, semantic dependencies and linked objects with the [aggregate entry point](../language/Main.lean). Registered challenges still select entries in the [approved catalogue](../review/challenges.toml). Wasm, sampling and mixed batches keep the aggregate path. New data requires a contract and a question. A new judgment requires a reviewed library extension, a decoder, term builders and negative controls. The project cannot load a plugin.

## Six records with different lifetimes

| Record | Equality or validation needed | On change |
| --- | --- | --- |
| Build | Authenticated source graph, ordered imports, compiler and runtime, flags, platform, recipe, complete product inventory | Discard the installation when its provenance or contents fail |
| Statement | Closed type, subject, definitions it uses, interpretation, assumptions and scope | Re-establish the claim or supply a checked transport |
| Derivation | Rules, terms, proof bodies, substitutions, ordered edges, evidence and relevant environment | Reconstruct the affected steps and audit their closure |
| Decision | Exact independent inputs, requested action, policy, review, checked derivation and result | Compute afresh, even on a hit |
| Source map | Document bytes, generated nodes and locations | Rebuild and compare with elaboration |
| Delivery | Session, document lifetime, version, worker generation, request, action and capture | Consume once or discard |

Use tagged, versioned encodings. A hash finds a candidate. Compare the full objects or check a proof relating them. The current [input digest](AUDIT.md#identify-a-submission) identifies a request. A list of declaration names alone misses a body change. A changed global review still invalidates an old format-1 packet. Carrying a reusable subproof into a new review requires a new decision and, on success, a new packet. Retain explicit refusal for an unsupported review or format.

**Regression control.** The [changed population test](../tests/test_language.py) creates a second local review in a temporary directory. The reader accepts `left` and `twin` in place of `left` and `right`. Separate Lean checks establish the changed membership. The same contract still verifies with the same goal digest, declaration names and derivation report. The review and input digests change, and the old packet is refused. A future impact predictor must flag this change even though the displayed verdict stays the same.

## Across separate invocations

A [reviewer-local build](PREPARATION.md) extends the lifetime of compiled imports across processes under a separately retained pin. Reconstruct the statement, derivation, decision and source locations for each request. When an editor presents a result, it must also check that the delivery is still current. The issuer may propose an earlier recipe. A recipient supplies their own installation and independently reconstructs the proof. Changing an approved proof body invalidates the build even when every declaration name and every client-visible statement survives.

For the four published edits, [repeated handoffs](../experiments/handoff/RESULTS.md#compare-repeated-decisions) paid both setup costs within three edits in each measured Entalith series. The comparator benefited from the same opportunity to prepare. No general break-even point follows. [Retesting combinations](../experiments/handoff/RESULTS.md#build-a-candidate) and [packing rows](../experiments/handoff/RESULTS.md#pack-a-row) remain research paths. Require a net saving through receipt before changing the default.

## Build once within a review session

[The opt-in CLI session](SESSION.md) serves successive requests. The default verification and offline audit still start from source. [The measured comparison](../experiments/session/README.md#successive-reviews) also exercises the same-goal batch and a single clean build across goals. The latter is an internal control. A release path with shared imports would need to preserve name resolution, policy and proof dependencies across arbitrary allowed inputs.

1. Start from the reviewer's lock, pinned toolchain and explicit source graph. Build in a private, empty directory. Keep the exact inventory and its authority in the trusted parent. The [editor installation](EDITOR.md#prepare-the-analyzer) and arbitrary workspace products are ineligible.
2. Separate immutable products from mutable request files. Restrict module resolution and executable loading to the approved paths. Bind compiler, linker, target, flags, runtime libraries and search paths for native builds. Check missing, extra, swapped and redirected files, including replacement of both a manifest and its products. Hashing a mutable directory leaves a race. Require an isolated read-only lifetime or stay on the clean path. State the local OS and toolchain assumptions. Persistent distribution needs an independent trust anchor and rollback policy.
3. Use a fresh verifier process per independent request, import only the selected closure and [replay reachable declarations](../audit/Kernel.lean) in a fresh kernel. An invalid source can still fail earlier. Never import a submitted object file. Verify the complete request echo and resulting report. Distinguish an unused session from an integrity failure. Refuse a compromised session, discard its products and require a separate clean run.
4. Compare the same canonical reports and packet bytes at a fixed review and schema, including failures and incomplete results. Across a version change compare the documented semantic fields and separately test migration or rejection. Disable any disagreeing path. Preserve the failing input.

[The implementation](ARCHITECTURE.md#reuse-compilation-within-a-review) uses a new private tree for each invocation. It keeps the authoritative bytes and inventory in memory and checks the selected snapshot around execution. The [installation assumptions](../SECURITY.md#review-sessions) exclude a hostile writer acting as the reviewer. The [linked driver](../experiments/session/native.py) stays in the experiment. Neither its executable nor an external manifest is accepted as an installed verifier.

## Recheck a project

[The board project](PROJECTS.md) has a projection producer, two consumers and an independent root. The reviewer chooses an ordered list or a finite permission set and the required contracts. The [project linker](../language/Linking.lean) resolves each `borrow` again, including failed lookups. No previous edge, name, failure or affected set determines what to check. The requested branch and the exported proof must agree at the closed `Raw` type. The proof excludes the consumer's private observation rows. Those are proved at the next step.

**Inside one graph**, the [kernel pool](../audit/Replay.lean) retains replayed declarations and names for proved expressions from successful modules. First traverse every original type, proof body and side condition. Repeat the axiom policy check over the full closure. Extend the kernel only with missing declarations. Intern identical proof terms, check each reference at the requested type and apply the final theorem to the independently chosen goal. A failed module contributes no exports or kernel extension. The [auditor](PROJECTS.md#hand-off-a-project) recomputes all proofs inline in a fresh kernel per module and compares the complete format-2 graph.

**Between requests**, the only proof calculation offered by `--reuse` is [a projection recipe](../language/Infer.lean). Recompute a basis from the current equations. Check the exact source, a solution with all free bits zero, a combination of independent rows for each projection and the resulting output bits. Those restrictions pick the same witness and mixes as deterministic reconstruction even when other choices would prove the same fact. A hit saves back substitution and the construction of the row combinations. It still needs validation, application of the soundness theorem and kernel checking. A well-formed miss triggers construction from the current data.

**Across reviews**, [the inventory](../tools/project_packet.py) for recipe selection covers the selected profile, schema, library, judgment, driver, transitive Lean and Python imports of the project verifier, toolchain and policy. Editing the frontend alone leaves this inventory unchanged. Editing the inference procedure or choosing a new driver changes it. The global lock still binds every decision and both packet formats. [The controls](../experiments/projects/reviews.py) also copy a new inventory onto old proposals. Passing that comparison can only enable a calculation attempt.

**Identify what was proved.** For each successful project module, [the driver](../language/ProjectDriver.lean) reports the exact root and step types as ground expressions. A natural literal is a number. A constant gives a round-tripping name and a count of zero universe levels. An application gives the function and its argument. The [host](../tools/project_report.py) hashes the canonical JSON pair `["entalith.ground/1", expression]` as `type_sha256`. It compares the last step with the root and each imported type with its provider. The kernel uses the actual expressions throughout.

The [independent expression readers](../experiments/projects/README.md#check-the-translation-itself) recover a projection, a complete codebook or a [full address request](../experiments/projects/AddressReadback.lean) from the actual Lean type. For a codebook, the consumer asks for exactly one table premise. Even an entry that its filter ignores is part of that premise. Changing an unused entry or the epoch changes the expression. That matters when two different tables would give the same answer to this reader.

The statement identity also covers the contract name, target data, reachable statement names, profile, schema, library, goal declaration, Lean revision and contents of the library imports. This conservatively counts any edit to a selected library file. It makes no claim of logical inequivalence. The derivation identity adds the selected verification environment, evidence, steps, dependencies, assumptions and ordered imports. A driver rename can change a derivation without changing the type. A [shifted branch argument](../experiments/projects/README.md#change-the-review) changes the type even when all displayed names agree.

**Forecast before verification.** [The predictor](../repair/project.py) reads the authorized files and previously reported dependencies. It even flags unresolved dependencies. The [results](../experiments/projects/README.md#predict-before-checking) show why a changed local answer should eventually be distinguished from an affected export. The forecast cannot skip a check. [Address readback](../experiments/projects/AddressReadback.lean) separately recovers the graph question and exported address data at the expression boundary.

**Measure actual impact after verification.** The [prediction table](../experiments/projects/PROTOCOL.md) fixes the expected changes before the run. Compare a statement, a derivation including ordered incoming evidence, and the exact source separately. A replacement witness can change both consumers while the public statement stays fixed. A changed local display can leave the exported proof intact. All lookups, locations, decisions and policy checks run again even for unchanged files. The [results](../experiments/projects/README.md) separate unnecessary invalidations from the cost of those deliberate revisits. The design provides no persistent authority for negative lookups or cached decisions.

**What to keep.** On the [declared seven-request workload](../experiments/projects/README.md#what-paid-for-itself), sharing declarations reduced total time in all five pairs. Adding term references saved time in four of five sequential pairs and all five batch pairs. One slow first round outweighed the four sequential savings in the aggregate. The combined method beat independent kernels in all five pairs for each workload. Reusing an earlier packet saved calculation work but shortened only two of five runs. Counting just the six requests with a predecessor, four of five runs improved. It missed the four-pair threshold. Keep it for edit comparisons and proposed calculations. The default session needs no prior packet. The audit remains independent.

**Through independent receipt.** The [six-round comparison](../experiments/handoff/BOARD.md) separates local compiler products from earlier calculations. Preparing both roles recovered its cost at the second request in every round. Adding the original packet to that path was faster three times and slower three times. Retain `--reuse` for diagnostics. For one cold audit, use the source route.

## Editor responsiveness and host selection

Keep one strict frontend. Request compact typed views on demand and keep navigation metadata in the same version as the text. Schedule the newest work per document, promote foreground queries with a bounded wait for background work, and separate preview capacity from verification. Limit queue, bytes, workers and outstanding responses. Correlate each reply or drain a cancelled reply before reusing a serial channel. A cancelled request must still complete at the protocol boundary. A dead worker retires its generation and dependent views. Neither event changes a previously written packet.

The [Python host](../server/session.py) uses a single Lean analysis worker. Its [queue](../server/scheduler.py) keeps each pending document's position across replacements and serves the oldest entry after four overtakes. Preview and verification have distinct slots. The [32-document comparison](../experiments/session/README.md#foreground-and-background) varies promotion and compact encoding separately. Both [real clients](../experiments/session/README.md#two-open-buffers) can still repair a document during an unrelated verification. A subsequent full replacement or reopen can restore synchronization after save disagreement. Diagnostics on a non-ASCII edit and menus inside an unnamed block have separate controls.

Test a new host only for a reproduced packaging or isolation failure, or a measured residual bottleneck after fixing the protocol and scheduling. Try a native Lean entry point for direct queries or a small Rust supervisor for process control, depending on the cause. Compare the same wire, clients and workload. Require a repeatable benefit after setup and maintenance. A serialization benchmark alone cannot select the host. Keep a single maintained production path.

## Keep a relation when the question needs it

A translated certificate proves the current answer directly. A preservation submission also carries a proof for the earlier question. The reviewer chooses both questions and the claim. In the [two paired repairs](../experiments/maintenance/COSTS.md#reusing-the-earlier-theorem) a substitution needed fewer proposal calls but added work at **both** ends of the handoff. A relation can be useful evidence even when a fresh derivation is cheaper. Keep the routes explicit.

## How to decide

Report three primary costs separately. Measure a one-shot offline audit, cumulative time for a fixed sequence of edits including preparation, and a known batch of independent questions. Freeze the task mix, limits, number of consecutive changes, primary metric and allowed regressions before comparison. Rotate order across [at least five paired runs](RESEARCH.md#authoring-and-repair), keep failures and publish raw cases. Compare single and grouped requests, cold and warm runs, with and without each optimization. Report preparation, median and tail response, time to drain all work, peak resources and cumulative time through each edit. Show when preparation pays back. A winner on repeated edits need not win on a single audit.

**Alternative to test.** Export the fully applied proof and its declaration closure as [Lean data](https://lean-lang.org/doc/reference/4.36.0/External-Kernels/). Recheck it with a separate kernel. Require a trusted derivation of the intended root type and definitions, proof of root presence, the axiom policy and the source and artifact bindings. A well-typed export with the requested declaration removed must fail the handoff. Compare total envelope size, decoding limits, extraction cost and single-audit time. Keep the experiment outside the release path if it loses independent goal reconstruction or cannot justify its cost.

Correctness comes first. Require zero missed invalidations, false approvals or unexplained differential results on the published controls. Retain only optimizations that save work on their declared workload after all costs. If none qualify, publish the result and keep S21 open. The [application and authoring criteria](ROADMAP.md#10--demonstrate-reuse-and-maintenance) still require independent users and real callers.
