# Design decisions

These decisions guide experiments. Consult the [validation record](VALIDATION.md) for shipped behavior and evidence. Keep identifiers stable. A replacement records the old ID, new evidence, rejected alternative and reason for reopening.

## Project commitments

| ID | Decision | Rationale and review condition |
| --- | --- | --- |
| ADR-001 | Keep applications in their existing languages | Migration would change the subject being verified |
| ADR-002 | Start with Lean 4 as the proof kernel | Reassess with evidence of an expressiveness or replay barrier |
| ADR-003 | Track trust, scope and status independently | A solver exit code cannot encode these dimensions |
| ADR-004 | Use graph and binary witnesses as initial cases | Existing mathematics permits direct comparison |
| ADR-005 | Compare source extraction and Wasm inspection | Choose by remaining obligations under comparable contracts |
| ADR-006 | Prioritize a small Wasm proof | Revisit the first target if a verified source bridge is simpler |
| ADR-007 | Preserve separate execution semantics | Rust panic, undefined behavior and Wasm traps require explicit relations |
| ADR-008 | Lock claims and policy independently | A weakened specification requires separate review |
| ADR-009 | Deliver the language at 0.1 | Additional backends must not postpone the basic user workflow |
| ADR-010 | Keep an independent repository | External cases enter by pinned revision and explicit arguments |
| ADR-011 | Use Entalith, `.ent` and `entalith` | Check package and distribution names before publishing |
| ADR-012 | Order work by evidence | Dates record measurements and releases, never readiness |
| ADR-013 | Separate statement, implementation and result identity | Each can change independently |
| ADR-014 | Own the language rules and reuse proof engines | Compare against the same proof written directly in Lean |

## Implementation hypotheses

| ID | Choice | Evidence that could change it |
| --- | --- | --- |
| ADR-015 | Native Lean propositions plus explicit executable fragments | An actual application requiring reified higher-order reasoning |
| ADR-016 | Isolate a Lean/Std Core and audit theorem dependencies | A justified extension belongs in a separate package and proof profile |
| ADR-017 | Try a restricted Lean-hosted frontend first | Poor source spans, grammar isolation or diagnostics justify a thin standalone parser |
| ADR-018 | Require a checked real target by 0.0.5 and Wasm by 0.2 | Reduce the function or supported subset if blocked. Keep the proof requirement |
| ADR-019 | Study uncertain recovery as the first research question | Compare with direct composition and independently checked exclusion of rival outputs |

## Findings from the first studies

**ADR-020 · Require evidence at invocation.** A module digest plus a valid initializer was a plausible shortcut. In the [product study](MEASUREMENTS.md#field-multiplication), one host write changed an answer without changing the module. State the protected byte range in the claim. A proof of host isolation or a fresh instance can discharge that premise.

**ADR-021 · Distinguish lower and upper evidence.** A list of remaining outputs alone cannot distinguish real ambiguity from approximation. Retain feasible witnesses separately from upper bounds. Reassess the cost of explicitly storing lower witnesses when a direct existence proof is available. See the [decision rules](SEMANTICS.md#inference-with-incomplete-search).

**ADR-022 · Separate graph acceptance from production use.** Proving the public constructor alone would leave sign reconstruction and persistence unexamined. Start with the common mathematical invariant and then cover the [actual caller](QRISTAL.md#production-path). Recheck that path whenever updating the input revision.

## Architecture after the comparative studies

The [comparison](COMPARISON.md) records the alternatives and evidence. These decisions constrain the proposed design. They leave the implementation open.

**ADR-023 · Require reconstruction for every transformation.** A list of successful tasks cannot account for a dropped subgoal or a retained law. Use the same checked implication for specialization, decomposition and local execution rules. Revisit the representation if dependent obligations cannot be encoded without a second trusted type checker.

**ADR-024 · Make the interpretation part of the statement.** The Loom study changes the answer by changing only the selected choice or correctness mode. Require explicit modes where relevant and local soundness theorems. Reconsider sharing an execution calculus if two real targets have checked translations into it.

**ADR-025 · Separate a statement, its derivation and an approval decision.** A proof edit can change trusted axioms without changing the statement. A policy edit can change admission without changing either. Test the [change matrix](ARCHITECTURE.md#what-can-change-independently) against clean replay. Disable reuse on any discrepancy.

**ADR-026 · Start with one complete user journey.** Carry one two-branch recovery example from a typed goal through an independently replayed conclusion, alongside the first compiled kernel. Run the direct Lean and direct exclusion controls before investing in multiple backends. If the language saves no repeated work, redesign the authoring path before freezing syntax.

**ADR-027 · Allow checked joins, measure precision.** The Why3 study shows repeated continuations can dominate the printed task. Give each summary an explicit coverage proof. Keep direct expansion for comparison and use it when a summary hides necessary facts or increases total replay cost.

## Decisions exercised in 0.0.1

**ADR-028 · Give the reviewer the root.** Select the challenge outside the submitted file. Assemble only registered arrows between named closed propositions, then check the result at that independent root. This rejects an alias even when it unfolds to the same proposition. A more permissive import needs an explicit correspondence, a negative substitution test and a reason to change the [grammar](LANGUAGE.md#plan-grammar).

**ADR-029 · Check source identity and theorem dependencies separately.** An unchanged signature can hide a different parser. Conversely an imported module can contain an axiom that a particular theorem never uses. Match the entire local source lock, then recheck and report the selected dependency closure. This can invalidate unrelated work. Allow finer reuse only after the [change matrix](ARCHITECTURE.md#what-can-change-independently) agrees with clean replay.

**ADR-030 · Keep both repairs.** With only two ordered bounds, [the interval result](SEMANTICS.md#what-the-bounds-determine) makes agreement on the upper set necessary for a forced unique output. The exact model can rule out a spurious rival even when that agreement is false. Keep a direct exclusion rule beside the split. Compare their costs on actual encodings before choosing a default.

**ADR-031 · Start execution work on the product export.** The [two inventories](MEASUREMENTS.md#two-views-of-the-lookup) give a single 25-instruction function with no calls or stores for the product, while the triangle module includes indirect calls and allocation machinery. MIR exposes typed arrays and explicit assertions but leaves host memory outside its model. Start with the product's mathematical lookup and table integrity, then require a checked relation to the selected implementation. Reopen ADR-006 if a source route proves the same contract with fewer unverified assumptions. The original plan placed exact Wasm invocation at 0.2. ADR-032 updates that sequencing.

## Decisions exercised in 0.0.5

**ADR-032 · Bind a small executable image.** This advances one invocation proof from ADR-031 and meets ADR-018 early for one target. The 903-byte [product module](TARGET.md) needs one block and one active segment. This makes narrowing, bounds, mutable memory and the result visible in one proof. A source proof alone leaves those links open. A header edit can move the table without changing any instruction. Read sizes and memory layout from the image and feed those fields into instantiation. Compare them separately to the initial layout requirement. Keep validation soundness for a reusable fragment and a second module at 0.2.

**ADR-033 · Specialize inside the auditor.** Schema 2 pairs a registered theorem with closed data arguments and independent premise and result names. Reconstruct the application in Lean. Comparing only elaborated types by conversion could silently identify two exposures. Require nominal agreement or the exact application body behind the chosen law. The [binding controls](LANGUAGE.md#reviewed-specializations) include a discarded argument with a forbidden dependency. Keep the candidate grammar unchanged until a user can author declarations under the same boundary.

**ADR-034 · Keep domain checks out of Core.** The binary system and net-flow checks share [one theorem](../library/Certificate.lean) for applying a sound checker. They keep distinct notions of feasibility, vertex coverage and identity. Relabeling both a system and its witness preserves their mutual agreement, so the affine conclusion also binds a separately supplied index. Isolate upstream graph dependencies in the Qristal adapter. A universal matrix or graph data format in Core would conflate these premises. Reconsider a shared encoding only after measuring repeated work on additional domains.

**ADR-035 · Separate publication permission from the payload.** An exposure flag alone lets an empty pair of slots inherit a static reader result. Track both proposed bytes and their stamps. The [two-job proof](SEMANTICS.md#publication-safety) checks every stored report against its region, requires coverage by the actual reports at issuance and supplies a feasible explanation. Require an issuance witness as well. A permanently quiet implementation could otherwise pass. Reopen the model for additional jobs, epochs, ownership or liveness.

**ADR-036 · Require proof after translation.** The [bounded computation](COMPARISON.md#one-bounded-computation) and [Rust trials](SOURCE.md) separate generated definitions, solver statuses and checked conclusions. Retain the package-free direct path. The trials used unequal proof effort. [Compare matched attempts](RESEARCH.md#matched-effort) before attributing a cost difference to a tool. Reconsider an adapter when its proof closes the same root under an approved policy, including the translation assumptions, and reduces measured recurring effort.

**ADR-037 · Share a checked encoding across the trust boundary.** The [byte format](../encoding/Octets.lean) preserves trailing zeros and admits one successful payload per code. Both the file comparison and the decoder use its operations. Keep it independent of Core and Wasm. For larger artifacts measure packing and kernel conversion before replacing the representation. A replacement needs an equivalent byte-identity argument.

## Decisions exercised in 0.1

**ADR-038 · Keep two inputs to a single proof checker.** A user can submit new observations as data. A [separate reviewer file](../goals/recovery.json) fixes the semantic inputs without proof names or witnesses. The [frontend](../language/Elaborate.lean) compares the contract and elaborates each rule. Both new and earlier sources then use [one assembler](../audit/Assemble.lean) and [one replay path](../audit/Replay.lean). A source that can select its own weaker root would defeat ADR-028. Revisit the representation if the [direct comparison](../experiments/authoring/Compare.lean) ever checks a different type or a new import requires arbitrary host elaboration.

**ADR-039 · Make observation identity explicit.** A unique projection is sufficient to determine a public answer. Four [one-bit cases](VALIDATION.md#precision-of-the-proof-route) showed that this premise can also be too strong. Permit a certificate for the composed observation after [proving the composition law](../library/binary/View.lean). Keep both routes. Refuse a second view conversion on already aligned evidence. Reopen this interface when a real caller needs a partial or effectful decoder.

**ADR-040 · Reconstruct the decision offline.** [A proof bundle](AUDIT.md#what-a-reviewer-can-inspect) contains candidate source and evidence. Independent review fixes the goal, policy, checked implementation and toolchain. Comparing a report digest would allow an author to replace a witness and recalculate the digest. Replay first, then compare the entire canonical packet. Changing any approved source invalidates prior receipts, even for unrelated edits. Allow reuse only after the [change matrix](ARCHITECTURE.md#what-can-change-independently) agrees with independent replay.

**ADR-041 · Expand repeated branch applications before checking.** The [initial edits](../experiments/authoring/README.md#first-results) took more proof lines in explicit contracts than direct Lean. With `agree over branches` the branch list supplies the expected order and each certificate determines its proof route. The resulting applications must check individually and appear in the report. Leave search to an optional data producer. Revisit the abstraction if a new family needs special cases in the common auditor, if evidence after an unresolved gap is misreported, or if repeated authoring work stays high on fresh programs.

**ADR-042 · Track existence over a union.** Requiring a witness in each branch excluded a [true contract](../contracts/gate.ent) in which one branch imposes contradictory equations. A missing witness by itself cannot exclude a branch. Reuse the proved contradiction checker, record each branch in the [coverage proof](SEMANTICS.md#public-observations) and require its presence index to be true at the root. The language reports later diagnostics after an open slot separately from verified steps. Revisit the choice of proof index if future summaries can prove agreement without deciding whether their own regions are inhabited.

## Decisions exercised in 0.2

**ADR-043 · Check exact consumption and stack shape.** The [grammar](../encoding/Grammar.lean) interprets each production on byte lists and on packed cursors. This keeps length and section edits visible to both semantics. Use a separate inductive typing relation. The [correspondence proof](TARGET.md#supported-binary-grammar) can still preserve an incorrect production. Retain a differential corpus and revisit the grammar before adding alternate section shapes.

**ADR-044 · Give program results an unbudgeted meaning.** Fuel belongs to verification. [Typed totality, cost and uniqueness](TARGET.md#evaluation-and-traps) justify lifting a completed evaluation. Traps expose memory, including earlier writes. The [two-call interface](TARGET.md#two-calls) requires an explicit host transition and its frame proof. Loops, concurrency or failing host allocation require new semantics before they enter a contract.

**ADR-045 · Distinguish universal contracts from observations of a file.** [One trace](LANGUAGE.md#write-an-execution-trace) can be verified on a new image without adding a trusted module. Fix its events, build, digest and ABI outside the candidate. Use the complete marked image as a proof argument. Universal prestate and poststate claims still require a reviewed interpretation. A counterexample can support a trace even when it rules out the universal argument.

**ADR-046 · Reuse evidence only in its proved scope.** The [exact join](../library/Join.lean) can preserve a continuation over all reachable states. A [checkpoint](../library/wasm/Resume.lean) carries a particular reached state under the same export, label, bytes and event prefix. Their proof obligations differ. Keep the [joint controls](../experiments/execution/README.md) for lost decisions, changed inputs and complete replay. Build a checkpoint inside the same verified environment. If it crosses a process boundary, treat it as a proposal. Replay a derivation of `loaded` and `reached` under the selected definitions, toolchain and policy before trusting the state. Never infer those facts from a memory digest, saved answer or caller-provided object. If reconstruction costs as much as checking from scratch, use full replay. S21 must compare both paths after interpretation changes.

**ADR-047 · Keep resource limits separate from program meaning.** A [small Rust crate](../experiments/status/README.md) uses no table, extra local, control block or data section. Requiring any one of these makes a compiler's omission of unused machinery look like a typing failure. Accept absence through the same grammar, require the extra local for index 2, and check section boundaries even at end of file. The [profile](../library/wasm/Trace.lean) limits instruction count outside the observation contract. Change that limit only with new cost and rejection controls.

## Proposed beyond 0.2

**ADR-048 · Test direct calls before loops.** The [graph inventory](../experiments/wasm/inspection.json) has 120 direct calls, 22 indirect calls, 37 loops and 41 global accesses. These static counts say nothing about reachability. First select a real caller and test a direct, nonrecursive call to one verified export. Use structured instructions with a typed label stack and an explicit return continuation. Require a translation from the existing setup, block and finish representation preserving typing, effects, cost and traps on all old programs. Introduce globals only with instance ownership and a frame for their writes. Introduce loops only with a separate account of divergence and an invariant or termination argument where required. Keep rejecting unsupported forms. Reopen the order if the selected caller requires another effect first or an independently replayed source refinement closes the same gap.

## Decisions exercised in 0.3

**ADR-049 · Identify one immutable goal.** A frozen wrapper around mutable lists allowed a [goal and model to diverge](VALIDATION-030.md#compare-with-02). Copying the list in one generator would leave other callers exposed. Keep the canonical value once, derive every view from it and compare the entire decoded Lean input before reporting even a refusal. Bind the review, policy and toolchain outside the source. Reopen the wire representation if large inputs justify streaming and the new decoder can demonstrate the same identity check on every exit.

**ADR-050 · Share the strict frontend and isolate recovery.** A second parser in each client would have to predict branch expansion, slot ownership and theorem specialization. Project the same [typed applications](ANALYSIS.md) and preserve the first blocked rule. Index declarations from the surviving records for navigation. No recovered record enters replay. Revisit incremental parsing after a measured latency problem and require agreement on the [current controls](VALIDATION.md#analysis-and-replay).

**ADR-051 · Install the analysis environment explicitly.** Opening a submission must work without discovering a workspace toolchain or running the project's build. [Prepare](EDITOR.md#prepare-the-analyzer) the reviewed catalogue once, outside the candidate directory. Use the same Lean service for the CLI and LSP. Keep highlighters functional alone. Reconsider project configuration only with a separate trust decision and tests of an untrusted workspace.

**ADR-052 · Scope delivery to one request.** A content digest alone can repeat after undo. Bind the current document lifetime, version, worker generation, request, command and observed inputs to a one-use [ticket](../server/lifetime.py). Compare the actual CLI result and live inputs before writing a bundle. Separate the [mathematical invariant](../experiments/editor/README.md#what-the-delivery-proof-establishes) from the client experiments. Reopen the design before adding streaming results, partial approvals or remote files.

**ADR-053 · Preserve the independent replay path.** The [editor](ARCHITECTURE.md#editor-and-verifier) sends data to the ordinary CLI. A successful approval requires the same proof and packet a reviewer could reconstruct with the editor stopped. This choice costs a fresh compilation on every review. Retain the separate analysis process for interaction. Consider reuse only after a new method reproduces the complete independent result under changes of statements, policy, programs and goals.

## Decisions exercised in 0.4

**ADR-054 · Derive alternatives from typed obligations.** A list of example-specific replacements would break under renamed steps and repeated arguments. Compute matching types in the same [Lean analysis](ANALYSIS.md) used for navigation. Search one introduction per missing premise using existing evidence and reassemble the resulting document. The connected derivation requirement can retire earlier steps. Include those removals in the preview. Consider deeper search once a measured need warrants explicit resource limits and a way to explain competing routes.

**ADR-055 · Keep generation optional.** Replacing a whole contract with [producer output](../experiments/authoring/README.md#suggest-a-certificate) loses authored names, comments and valid witness choices. Ask for digits, check them and offer only evidence edits. The independent goal and the final verification stay outside generation. Reconsider this interface when another domain needs a different evidence representation and has matching negative controls.

**ADR-056 · Separate preview, resolution and verification.** A ready-to-apply text edit can outlive its proof inputs even when the buffer looks identical. Use a fresh local offer and consume it after checking the [same saved inputs](ARCHITECTURE.md#repair-boundary). Clients check the active document again, make a single edit and leave verification to a separate command. The [late response controls](../experiments/repair/guards.py) test this boundary. Reopen it for remote documents or transactional editing only after specifying observation, expiry and rollback semantics.

## Decisions exercised in 0.5

**ADR-057 · Make the external question independent of the proof route.** The [sampling proposition](../library/sampling/Contract.lean) names the bytes, export, alternatives, observation and answer. An implementation could instead certify only that the scheduler reported a result. That would leave the execution meaning implicit and prevent comparison with a direct proof. Attach credits to the review request and the scheduled evidence. [Compare the elaborated root](../tests/SamplingReplay.lean) with a separate pointwise theorem. Reopen the root design if a caller needs a resource guarantee as part of the result itself.

**ADR-058 · Separate exact evidence from one-sided bounds.** The [return theorem](../library/sampling/Program.lean) proves exact membership and provides a directional bound. An interval overlap alone admits spurious rivals. Reserve existence and conflict for exact witnesses and allow a screen to supply exclusions. The [comparison](../experiments/sampling/README.md#how-many-confirmations-are-lost) retains both bounds and a direct route. Reconsider the default when a different rounding rule, domain or measured tradeoff changes the conclusion.

**ADR-059 · Charge on reservation.** Charging on completion would let cancellation hide attempted work. The [single-lease controller](../library/search/Scheduler.lean) consumes a credit at issuance and never reuses a retired ticket. Its [simulation](../library/search/Machine.lean) compares an executable balance with an inductive count of issued tickets. A failed result leaves the lease live. Revisit identities, attachment and atomicity before allowing multiple leases, distributed workers or recovery across distinct histories.

**ADR-060 · Resume by replaying submitted events.** A stored queue would need a separately authenticated link to the review inputs and a proof of reachability. The [draft command](../bin/entalith-search) reconstructs the paused state from ordinary source. It supplies no approved checkpoint. Keep this path as a reference for [the reuse experiments](ROADMAP.md#06-to-09--test-changes-across-projects). Consider a checkpoint only with full agreement under changes and a measured improvement including validation costs.

**ADR-061 · Check a recovered expression against a specification.** Interchanging the two loads in the [pair program](../experiments/sampling/README.md#rebuild-the-programs) preserves the result and changes the decoded instruction list. Listing acceptable orders would require separate entries for regrouping, constant folding and mask changes. [Symbolic evaluation](../library/wasm/Linear.lean) proves the expression computed by a restricted instruction fragment. The [sampler theorem](../library/sampling/Program.lean) then checks the expression against its domain. Keep an outcome-equivalent program outside the fragment as a refusal control. Extend the interpreter only with a proof relating each new operation to execution.

**ADR-062 · Check both sides of a request at a pause.** Waiting for a global answer can leave a request open after a witness has refuted it. Characterize both [necessity and possibility](SEMANTICS.md#coverage-at-a-pause) between the bounds. Require a positive proof to issue a packet. A failed final match after settlement has a separate refutation theorem. Revisit the endpoint test if additional correlations constrain which intermediate sets are allowed.

**ADR-063 · Include the spacing of possible measurements.** Continuous interval overlap can admit a rival after adding only unreachable values to an observation. Combine the error bound with a [proved stride](SEMANTICS.md#which-values-can-be-returned) in the same units. Test for a common multiple in either screen. Keep the independent goal intact even when two bands admit exactly the same results. A future sampler needs its own proof of spacing. A stride of one can represent arbitrary integral values.

## Decisions exercised in 0.6

**ADR-064 · Reuse builds under a verifier's control.** A larger import graph [increased cold cost](VALIDATION-050.md#fresh-verification-cost-for-the-same-contract). [The paired study](../experiments/session/README.md#successive-reviews) now compares a process-private compiler store with fresh verification, a native driver and two kinds of batching. Offer [sessions](SESSION.md) for successive edits. Keep ADR-053 as the reference for recipients. Do not distribute products or trust editor manifests. Disable reuse on any unexplained disagreement or loss of isolation. Reopen the choice if preparation and copying cost more than they save on that workload.

**ADR-065 · Check what crosses a change.** The [strict history proof](../experiments/session/README.md#what-can-cross-a-pause) rules out even an arbitrary final-state recognizer in the presence of an inserted refused event that leaves the state unchanged. Bind continuations to a successful prefix and its precise context. Charge validation of that prefix on replay. Keep ADR-060 and full replay for public handoffs. Reconsider storage with repeated end-to-end savings and an independently checked derivation across edits.

**ADR-066 · Make the host replaceable.** Keep the Python transport and the Lean worker. [Queue and frame controls](../experiments/session/README.md#foreground-and-background) separate the costs of scheduling and serialization. Move grammar menus into Lean. Drain cancelled calls while preserving ADR-052 for actual worker loss. A [raw observation decoder](../experiments/session/README.md#independent-goal-bytes) agrees on a fixed corpus. Require a full profile comparison before moving the goal boundary. Revisit the runtime only for a residual, reproducible packaging, isolation or response problem.

## Decisions exercised in 0.7

**ADR-067 · Bind project evidence to independent roots.** The [selection](PROJECTS.md#choose-the-files) fixes an ordered namespace and questions before the author supplies a manifest. Only a proof from a successful earlier module can justify `borrow`. A reviewer checks the complete graph with [a new packet format](PROJECTS.md#hand-off-a-project). A name or displayed answer alone would let a changed premise pass. Revisit the flat namespace when an application needs separately versioned dependencies or a checked transport between different subjects.

**ADR-068 · Share checked terms within one graph.** Bind the kernel to one immutable environment. Traverse every expanded proof before using references, commit only after module success and recheck the type of each reference. [Inline audit](ARCHITECTURE.md#one-proof-graph-per-request) is the comparison path. Across invocations keep only a proposed calculation. Reconstruct the deterministic witness on a miss. Disable the optimization on a disagreement in a statement, refusal, dependency, assumption or packet byte.

**ADR-069 · Retain one authority for every review.** [An inventory](REUSE.md#recheck-a-project) can spare calculation work after a disjoint profile edit. A digest of names alone misses changes to bodies. A complete lock still binds approval and audit. Treat every proposed recipe as user data, even with a matching inventory. Consider finer invalidation only with measured savings, explicit tracking of resolution failures and independent rechecks under changed reviews.

**ADR-070 · Isolate a profile at the entry point.** [Direct observation verification](../experiments/projects/README.md) reads the captured goal in Lean and cross-checks the existing host interpretation. The [review](../review/profiles.toml) supplies module names. Bind them to the driver's actual import and judgment. A common audit layer consumes closed proof terms. Keep the aggregate driver for other profiles and as a differential control. Require independent reference types, equivalent decisions and measured build isolation before moving another interpretation. Preserve ADR-066 until a measured host problem warrants a change.

**ADR-071 · Publish complete groups of facts.** A contract that fails its final check has no public steps. A provider that only needs to establish several projections can [state those facts directly](PROJECTS.md#export-only-the-projections). Form a conjunction of their actual types and publish the named components after the kernel checks the whole proof. The [module table](../audit/Modules.lean) carries each checked step and profile metadata separately. This permits different epochs with no extra display contract. Use separate modules when failure must be independent. Require an application and type-preservation evidence before extending the export vocabulary.

## Decisions exercised in 0.8

**ADR-072 · Keep the original user task independent of a library extension.** The [author](../experiments/application/TRIAL.md) used 0.7 on preselected changes. A declaration of success requires agreement on the goal, assumptions and recipient outcome. The [encoder study](CODEBOOK.md) answers an additional question over all records. Its new implementation, evidence and proofs are separate costs. Retain the original submissions and direct baseline when testing later interfaces.

**ADR-073 · Make a reusable fact a typed export.** A [table guarantee](SEMANTICS.md#table-observations) quantifies over every input. Consumers supply different masks and can prove opposing kinds of outcome. The [driver](../language/ProjectDriver.lean) handles publication, replay and failure. The [profile](../language/Codebook.lean) supplies the judgment, local obligations and actual proof steps. Publishing part of a failed group would invalidate the dependency graph. Revisit this split if a new profile must teach the graph driver a domain rule.

**ADR-074 · Separate public questions from read permission.** The [helper split comparison](../experiments/projects/SCOPE.md) supports a finite grant as an option. A grant can authorize an unused file on a later invocation. Bind the complete selection to the review and keep the ordered form for a reviewer who needs a fixed layout. Never infer a grant from a submitted import. Reconsider if preserving independent roots could instead be achieved with fewer permissions.

**ADR-075 · Preserve the distinction between a recorded return and an execution theorem.** Three compiled literal wrappers [exceeded the artifact limit](../experiments/application/registry/README.md#rebuild-and-compare). Check recorded bytes, expose the entire [transfer](../experiments/application/README.md#from-a-finite-table-to-the-contract) and offer a separate rebuild. Changing the execution model requires a demonstrated need and evidence of semantics for the added behavior. A larger byte allowance cannot supply that evidence.

**ADR-076 · Check a repair at the same transition.** For [an incorrect retention list](REPAIR.md#repair-one-narrowing-step) the screen and queue determine a unique replacement. This permits a narrow suggestion. Withhold it when another event, the final claim or any protected input fails. Prove the transition law and rerun the whole schedule before a candidate reaches the user. Keep issuance behind verification of the saved file.

**ADR-077 · Treat negative maintenance results as design evidence.** [The primary comparison](../experiments/application/EFFORT.md) favored direct Lean on recurring time in both domains. Keep the common audit boundary. Before adding convenience forms, measure the effects of extra verifier invocations, diagnosis and handoff with comparable guarantees. A faster first result, a smaller packet or a lower compilation cost alone cannot meet S23.

## Decisions exercised in 0.9

**ADR-078 · Carry a theorem under an explicit relation.** [The observation lemmas](SEMANTICS.md#when-a-guarantee-survives) factor coverage, agreement and existence through the existing bridge. A row permutation preserves an exact combination. A different representation can preserve the reading without keeping that combination. Use a [checked single-branch substitution](CHANGE.md). A linear rule missed even a stored bit with an inverted encoding. Adding a checked shift covered [232 more pairs](VALIDATION.md#change-controls) in the finite comparison. Keep the limits visible. To justify more general output corrections, show what work they save over proving the new reading directly.

**ADR-079 · Let the recipient select the negative question.** A lost guarantee can mean an unexpected reading, a conflict or no possible input. Supply small data witnesses for the corresponding [distinct propositions](CHANGE.md#audit-a-loss). Derive the root from the question before checking any submission. Failed search, an ill-formed model and an unsupported execution all remain distinct from checked evidence of loss.

**ADR-080 · Predict work before replay and measure mistakes after it.** [Record a forecast](PROJECTS.md) with identities for the previous packet, project, selection and review. Replay without its advice. Keep the two [unnecessary predictions](../experiments/projects/README.md#predict-before-checking) visible. More precise propagation would require following the exported judgment independently of its provider's own goal. Retain full rechecking while that evidence is incomplete.

**ADR-081 · Share typed publication across three profiles.** A [relative address](ADDRESS.md) consumes a certified graph. A codebook reader consumes an encoder theorem. Both require local proof construction and a single checked export. They need different independent goal readers, obligations and input limits. Factor out the common driver operations, keep adapters explicit and [measure the remaining work](EXTENDING.md#what-the-address-cost). Do not allow submitted code to select a plugin.

**ADR-082 · Verify the next executable boundary.** The [literal modules](../experiments/application/registry/README.md#verify-the-consumer-of-the-measured-bytes) exceed the binary grammar in multiple ways. The consumer admits two exact execution proofs and a theorem connecting their composition to a measured table. This leaves the producer and capture in the assumptions. Require the same explicit interface and frame before replacing another assumption by an execution proof.

**ADR-083 · Rebuild from a small approved installation.** [Authenticate the inventory](../experiments/distribution/README.md) separately from the source archive, check optional native products against local receipts and keep a previous installation usable during an upgrade. Exchange data and questions across architectures. Reissue under a new review. The eight migration pairs establish a finite baseline for a later freeze.

**ADR-084 · Charge the path to a recipient.** [Sharing terms within a graph](../experiments/projects/README.md#what-paid-for-itself) met the paired threshold. Looking up a previous packet did not. Keep the latter optional. Preserve independent manual, generation and editor controls in the [maintenance protocol](../experiments/maintenance/PROTOCOL.md). [All 48 decisions](../experiments/maintenance/PILOT.md) were correct. Even removing every preview and application command from the eight primary edits leaves a 70.339 s deficit. Measure the work to explain and communicate the change as well as the solver. Report participant decisions separately from repeated machine timings and leave [human effects](../experiments/maintenance/HUMAN.md) to an independent study.

**ADR-085 · Distinguish a changed row from a lost dependency.** The [literal conflicts](../experiments/maintenance/DIAGNOSIS.md) start with the same edit position and lose different equations. [Parity](SEMANTICS.md#which-prior-premise-did-a-conflict-lose) relates a current pair to a specific earlier observation proof. Show the trace when its hypotheses hold. Keep this explanation out of the packet so a recipient can check the conflict using only the current question. Preserve the earlier implementation for the pilot and measure subsequent work separately.

## Decisions under test for 1.0

**ADR-086 · Keep the contract while replacing observations.** An [author](REPAIR.md#keep-the-contract-and-revise-the-facts) can start with the earlier saved proof and two independent questions. Stage only permitted row and epoch changes against Lean source occurrences. Review a new branch interpretation independently. Return to a two-source comparison on ambiguity. An editor action and a CLI proposal must refer to the same obligations and produce no approval.

**ADR-087 · Project the existing assembly.** Keep judgment types and matching with the [Lean assembler](../audit/Assemble.lean). Derive [diagnostics and edit locations](../repair/graph.py) from its ordered applications and the scanner. Trace consumed exports by label. Restrict a [stable forecast](PROJECTS.md#predict-an-edit) to comparable, complete records. Recheck each selected module. Compare every forecast with full replay before considering any further reduction in work.

**ADR-088 · Let each reviewer own compilation.** [Keep build products](PREPARATION.md) across invocations under an independent pin. Validate the full local inventory and input capture, then use a new kernel for each request. Keep the [source verifier](REPLAY.md) available for comparison and recovery. A mismatch, interrupted setup or changed input must leave the user without a new approved packet.

**ADR-089 · Keep faster arithmetic conditional on an end-to-end saving.** The [repair and packing theorems](SEMANTICS.md#repair-an-equation-combination) permit alternatives. Measured candidate costs, closure sizes and refusals matter to the recipient. The default path still solves anew and checks ordinary rows. Retest on a different distribution before adopting a more expensive generator or a larger declaration closure.

**ADR-090 · Score the explanation separately.** For a fixed conflict, an [earlier equation](SEMANTICS.md#which-prior-premise-did-a-conflict-lose) can be necessary to recover a bit while giving the same value on both submitted inputs. Audit the packet first and test the named occurrence against the pair. [Independent AI reproduction](../experiments/handoff/WALKTHROUGH.md) and [rehearsal of the timing instrument](../experiments/handoff/REHEARSAL.md) have separate endpoints. Neither counts toward human time savings.
