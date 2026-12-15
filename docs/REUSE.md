# What survives a change?

A reviewer accepts a byte from [ten events](../contracts/sampling/early.ent). After seven events the queue was paused. Another author resumes twice and continues with the same work. Could a saved queue establish that the new history is valid?

**Proved in a separate [Lean study](../experiments/sampling/Continuation.lean).** No. The mathematical [interactive controller](../library/search/Machine.lean) can ignore the second resume and reach exactly the same final state. Strict replay refuses that event. The [actual inspector](../language/SamplingReport.lean) stops there too, with three credits left. Even when the final proposition is true, the selected proof route can fail.

**Proposed for [0.6–1.0](ROADMAP.md#06-to-09--test-changes-across-projects).** Reuse checked work at the smallest boundary we can justify. Keep a complete, independently selected question and a fresh decision for each review. The [current workflow](AUDIT.md) remains the reference. The study adds no executable checkpoint or new packet format.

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

## Where meaning lives

| Owner | May produce | Must leave to another component |
| --- | --- | --- |
| Reviewer and trusted launcher | Independent goal, source and image snapshots, selected review, approved imports, policy, toolchain and resource limits | The project cannot nominate trusted code, override the goal or install tools |
| Lean language and domain libraries | Strict source elaboration, closed judgment, obligations and proof recipe. Separate recovery data and context-sensitive completion candidates | A partial parse, suggested witness or derived UI summary cannot supply a premise |
| Verifier and auditor | Reconstruct the term against the independent goal, check the transitive policy and replay in a fresh kernel. Compare the full packet on audit | No editor state, old verdict, producer or network service is required |
| Editor host and producers | Scheduling, document lifetimes, request framing, file observation, presentation and optional edits | Neither sets proof meaning nor certifies the selected files to an independent reviewer |

Today [Python](../tools/goals.py) interprets goal data, selects roots and prepares the request. [Lean](../language/Elaborate.lean) constructs the judgment and checks the submitted source against it. The [launcher](../tools/evidence.py) compares the decoded request and reported model. A compromised launcher could substitute inputs or misreport a result. Changing its language would leave that responsibility intact.

Move one profile end to end first. Give the verifier the independently captured goal bytes, separate from the authored source and from the packet. Preserve a strict, versioned input decoder and a distinct source elaborator. Compare both against independently written goal terms. Test duplicate keys before conversion to maps, unknown fields, omitted defaults, Boolean versus integer, bit order, trailing zero bytes, bounds and malformed encodings. Compare the full typed result, scope and refusal with the existing path. Require identical canonical goal bytes and `goal_sha256` across the supported corpus, or a new version with explicit migration or rejection. Retire overlapping host interpretation only after this comparison. Keep acquisition, selection, digest and output handling in the trust inventory until individually displaced.

A reviewed profile names its goal schema, interpretation, rules with soundness proofs, term builders, diagnostics and editor vocabulary. Select from a closed registry built with the release. The current [entry point](../language/Main.lean) transitively imports all four profiles through [elaboration](../language/Elaborate.lean). Separate profile entry points before claiming build isolation. Check the selected module set against the actual import and link graph. New data should require only a contract and challenge. A new judgment requires a reviewed library extension and its own negative control. Track how many unrelated files, dependencies and builds it touches. Keep the kernel, Core and transport independent of profile names.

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

## Build once within a review session

Start with an opt-in verifier session for successive requests. Keep the existing source-only verification and offline audit available without the session. Use the existing same-goal CLI batch as a control. Also measure the cost of checking a known group in one clean build. A batch that combines module sets needs its own isolation test. It cannot silently change name resolution, policy or proof dependencies.

1. Start from the reviewer's lock, pinned toolchain and explicit source graph. Build in a private, empty directory. Keep the exact inventory and its authority in the trusted parent. The [editor installation](EDITOR.md#prepare-the-analyzer) and arbitrary workspace products are ineligible.
2. Separate immutable products from mutable request files. Restrict module resolution and executable loading to the approved paths. Bind compiler, linker, target, flags, runtime libraries and search paths for native builds. Check missing, extra, swapped and redirected files, including replacement of both a manifest and its products. Hashing a mutable directory leaves a race. Require an isolated read-only lifetime or stay on the clean path. State the local OS and toolchain assumptions. Persistent distribution needs an independent trust anchor and rollback policy.
3. Use a fresh verifier process per independent request, import only the selected closure and [replay reachable declarations](../audit/Kernel.lean) in a fresh kernel. An invalid source can still fail earlier. Never import a submitted object file. Verify the complete request echo and resulting report. Distinguish an unused session from an integrity failure. Refuse a compromised session, discard its products and require a separate clean run.
4. Compare the same canonical reports and packet bytes at a fixed review and schema, including failures and incomplete results. Across a version change compare the documented semantic fields and separately test migration or rejection. Disable any disagreeing path. Preserve the failing input.

## Recheck a project

Use a data-only project with two roots that consume the same named proof and a third independent root. Each edge names an exported judgment and its evidence. Resolve it under a reviewer-approved root, import order and profile. Check the actual term at the requested type. Reject cycles, duplicate exports, escapes, ambiguous or missing references and undeclared dependencies. The project may suggest files. It cannot choose the review policy or supply executable configuration.

**Authority and format.** The reviewer fixes the public roots, expected types, artifact identities, allowed profile set and policy outside the project. Authors can propose local lemmas. Check their types and bodies transitively, including every imported axiom, at each use. A lemma offered as an independent premise needs explicit authority in the challenge. A project packet needs a new version that binds the ordered source and evidence graph, resolution rules and all required bytes. Reject missing edges and unsupported versions before approval.

Test a split lock alongside the global lock. Bind the shared verifier and its full dependencies, plus every selected profile and its transitive dependencies. The reviewer must authorize that exact combination. Add an unused profile, change a shared definition and introduce a forbidden axiom behind an unchanged lemma signature. The first edit should spare unrelated work. The last two must trigger rechecking or rejection. If the split misses a dependency, disable it. Format 1 continues to require its entire lock.

Before an edit, record the predicted affected set. Track all consulted declarations and failed lookups, including shadowing, defaults and rule selection. Invalidate conservatively where a read cannot be tracked. Compare against a separate clean reconstruction of every root, including those predicted unchanged. Check statements, used bodies, ordered premises, assumptions, locations and first failing obligation even when the final status stays the same. Publish missed invalidations and unnecessary rechecks separately.

For a hit, retain an actual previously checked proof object or proof recipe with all its dependencies. Check it in the new environment against the requested judgment and incorporate it into a newly reconstructed root. Report exactly which construction work was skipped. A fresh auditor must succeed with the cache deleted. Charge creation, transport, validation, storage, missed lookups and kernel replay. Reusing compiler output alone earns no proof-reuse credit.

## Editor responsiveness and host selection

Keep one strict frontend. Request compact typed views on demand and keep navigation metadata in the same version as the text. Schedule the newest work per document, promote foreground queries with a bounded wait for background work, and separate preview capacity from verification. Limit queue, bytes, workers and outstanding responses. Correlate each reply or drain a cancelled reply before reusing a serial channel. A cancelled request must still complete at the protocol boundary. A dead worker retires its generation and dependent views. Neither event changes a previously written packet.

Start with the current [Python host](../server/session.py) and Lean worker. Measure startup, memory, installation and maintenance. Use a 32-document burst, a short foreground edit behind dense edits, repair during verification, cancellation, worker loss, save mismatch, reopen, undo and non-ASCII recovery. Require progress for every live document, one reply per request and no stale publication. After a save mismatch, withhold verification until resynchronized. Test both clients. Include a partial declaration with an unnamed block and compare diagnostic recovery with and without an independent goal.

Test a new host only for a reproduced packaging or isolation failure, or a measured residual bottleneck after fixing the protocol and scheduling. Try a native Lean entry point for direct queries or a small Rust supervisor for process control, depending on the cause. Compare the same wire, clients and workload. Require a repeatable benefit after setup and maintenance. A serialization benchmark alone cannot select the host. Keep a single maintained production path.

## How to decide

Report three primary costs separately. Measure a one-shot offline audit, cumulative time for a fixed sequence of edits including preparation, and a known batch of independent questions. Freeze the task mix, limits, number of consecutive changes, primary metric and allowed regressions before comparison. Rotate order across [at least five paired runs](RESEARCH.md#authoring-and-repair), keep failures and publish raw cases. Compare single and grouped requests, cold and warm runs, with and without each optimization. Report preparation, median and tail response, time to drain all work, peak resources and cumulative time through each edit. Show when preparation pays back. A winner on repeated edits need not win on a single audit.

**Alternative to test.** Export the fully applied proof and its declaration closure as [Lean data](https://lean-lang.org/doc/reference/4.36.0/External-Kernels/). Recheck it with a separate kernel. Require a trusted derivation of the intended root type and definitions, proof of root presence, the axiom policy and the source and artifact bindings. A well-typed export with the requested declaration removed must fail the handoff. Compare total envelope size, decoding limits, extraction cost and single-audit time. Keep the experiment outside the release path if it loses independent goal reconstruction or cannot justify its cost.

Correctness comes first. Require zero missed invalidations, false approvals or unexplained differential results on the published controls. Retain only optimizations that save work on their declared workload after all costs. If none qualify, publish the result and keep S21 open. The [application and authoring criteria](ROADMAP.md#10--demonstrate-reuse-and-maintenance) still require independent users and real callers.
