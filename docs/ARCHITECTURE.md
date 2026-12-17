# Verification architecture

The [contract driver](AUDIT.md) reconstructs proof applications from a selected observation, an execution trace, a sampling decision, a claim about a change or a reviewed import. [Projects](EXTENDING.md) have their own drivers for typed exports. The [earlier plan driver](REPLAY.md) shares the assembler and fresh-kernel replay. Each target owns its interpretation. The common checker applies a proof at a specified proposition without knowing the target's domain.

A [project](PROJECTS.md) can reuse a proved judgment across files. See [what survives a change](REUSE.md) for the lifetime of each record. The [change matrix](#what-can-change-independently) defines the edits to exercise. The [roadmap](ROADMAP.md#06-to-09--test-changes-across-projects) gives the delivery order.

## Implemented boundary

```text
reviewer selects goal + source lock + policy
                   |
      collect statement dependencies
                   |
      bind registered or goal-selected bytes <----- file snapshot
                   |
      compare interpretation and type steps <------- source or evidence data
                   |
      trace types, arguments, bodies and axiom paths
                   |
      fresh kernel checks steps and root
                   |
      compare full evidence during audit
                   |
      scoped result or first blocking issue
```

| Component | Responsibility |
| --- | --- |
| [Core](CORE.md) | Claims and their implications, bridges and reconstruction. Only Lean's implicit Init and local Core modules enter the library |
| [Encoding](../encoding/Octets.lean) | One checked byte representation for the auditor, decoder and table reads. Depends only on Init |
| [Projection](../library/Projection.lean) and [intervals](../library/Intervals.lean) | Domain laws independent of the application and its checkout |
| [Quantitative composition](../library/Quantitative.lean) and [sampling](../library/sampling/Program.lean) | Transport directional bounds on a common domain. Prove what the selected program returns and which observations it permits |
| [Reservation model](../library/search/Scheduler.lean), [frontier](../library/search/Frontier.lean) and [machine](../library/search/Machine.lean) | Simulate a concrete scheduler. Preserve lower and upper evidence independently of the choice of sampler |
| [Decision](../library/search/Decision.lean) and [application contract](../library/sampling/Contract.lean) | Derive the same external proposition from a schedule or direct exclusion |
| [Qristal flow](../adapters/qristal/Flow.lean) | A separate integration layer relates a mathematical net flow to the upstream balance predicate |
| [Binary](../library/binary/Certificates.lean), [flow](../adapters/qristal/FlowCertificate.lean) and [invariants](../library/Protocol.lean) | Sound checks over separate models. The first two instantiate [one certificate rule](../library/Certificate.lean). The third discharges safety by induction |
| [Binary grammar](../encoding/Grammar.lean), [typing](../library/wasm/Typing.lean) and [machine](../library/wasm/Machine.lean) | Two readings of the grammar, a checked stack discipline and concrete operations over memory |
| [Execution](../library/wasm/Execution.lean) and [contracts](../library/wasm/Contract.lean) | Connect the fuel evaluator to unbudgeted behavior. Reuse one call and frame rule across the compiled images |
| [Trace](../library/wasm/Trace.lean) and [source frontend](../language/Invocation.lean) | Reconstruct one sequence on independently selected bytes. Supply the full marked integer as a term argument |
| [Review](../review/challenges.toml) | Independently selected roots, models, rule names and scope. [Proofs](../proofs/Reader.lean) supply the registered theorems |
| [Launcher](../tools/replay.py) | Match the source digests and Lean revision, build required modules from reviewed bytes and pass a request to Lean |
| [Goal decoder](../tools/goals.py) and [contract reader](../language/Syntax.lean) | Decode approved JSON and authored ASCII independently. Check every semantic field, preserve source spans and reject unrecognized syntax |
| [Observation laws](../library/binary/Observation.lean) and [view composition](../library/binary/View.lean) | Check agreement or impossibility per branch, then establish existence and agreement over the declared union |
| [Codebook laws](../library/codebook/Contract.lean) and [table interpreter](../language/Codebook.lean) | Certify every entry of a supplied byte table and prove either a common masked field or a conflict from matching inputs |
| [Project driver](../language/ProjectDriver.lean) | Sequence profile-specific judgments, resolve earlier exports through the shared linker and publish complete groups only after replay |
| [Elaborator](../language/Elaborate.lean) and [term construction](../language/Terms.lean) | Lower facts and branch families to applications of a fixed set of constructors and theorems. Candidate text cannot name host commands |
| [Plan reader](../audit/Plan.lean) and [assembler](../audit/Assemble.lean) | Read a bounded acyclic plan. [Resolve](../audit/Resolve.lean) typed data arguments and instantiated laws, then apply theorems at named propositions. A failed step retains its well-typed prefix |
| [Analysis](../language/Analysis.lean) | Use the strict frontend and its [typed obligations](../language/Obligations.lean) for queries. The [index](../language/Index.lean) can recover names after an error. No replay or approval path consumes this view |
| [Kernel interface](../audit/Kernel.lean) | Follow dependencies, inspect axioms, replay into an empty kernel and check a term at a supplied proposition. Compare a file to a reachable image declaration for registered goals. Trace and sampling goals place the marked bytes directly in the proposition |
| [Replay](../audit/Replay.lean) | Check the independent root, enforce policy, check the prefix and any complete proof in fresh kernels |
| [Contract coordinator](../language/Main.lean) and [plan coordinator](../audit/Main.lean) | Import only driver-selected modules and return result data. [Contract reports](../language/Report.lean) include spans, normalized inputs, typed premises and affected conclusions |
| [Bundle driver](../tools/evidence.py) | Reconstruct from bounded data under the selected expectation and compare the complete canonical packet. A saved report alone has no authority |

Build dependencies and proof dependencies differ. The launcher checks the whole local lock. It constructs a dependency graph and builds up to three ready modules together in a new directory. Even an unchanged contract can [cost more to verify](VALIDATION-050.md#fresh-verification-cost-for-the-same-contract) as the shared driver grows. The auditor follows the goal, applied rules, arguments and their laws. For opaque declarations it also checks the [partial implementation flag](../SECURITY.md#current-replay-boundary). The [prefix experiment](../experiments/execution/README.md#editing-a-trace) reuses a reached state in the fixed semantics. Public approval still requires fresh kernel replay.

### Reuse compilation within a review

The [launcher](../tools/replay.py) resolves a closed graph of approved source bytes for the driver and selected target. Both clean and session runs use the same resolver, topological build, request encoding, [echo check](../tools/evidence.py) and kernel. The editor catalogue and the session use this graph to decide which goals are available without external sources. The session checks availability before opening a build. Once imports have been selected, the build reads and checks the requested files again, even on a cache hit. The session specializes the lifetime of the compiler products.

1. The trusted [parent](../tools/review_session.py) fixes a review, installation and recipe. It owns the complete in-memory inventory. The versioned lock covers the implementation of that recipe.
2. Each command captures a new submission. Resolve even the restored imports, including their approved upstream bytes. Copy only selected products to a new tree. Build missing imports and keep the entry point in source form. Select a fixed search path, isolated from inherited Lean settings and the submitted files.
3. Verify exact contents, link counts, file types and modes. Restrict writes to separate scratch space during the child invocation. The child reconstructs a single request in a new process. Recheck the same tree and file identities, session review, installation metadata and original inventory. Only then retain the new compiler products.
4. Compare the complete echoed request and report bindings before issuing a packet. A failure during the trusted operation clears the parent and closes the session, including when the last comparison fails. Ordinary proof refusals are valid results.

The [protocol](SESSION.md) keeps compilation telemetry outside the proof. Neither session products nor a linked executable can be supplied to `audit`. The [native comparison](../experiments/session/native.py) adds linker and runtime dependencies and stays experimental. See the [local lifetime assumptions](../SECURITY.md#review-sessions).

### One proof graph per request

1. The [registry reader](../tools/profiles.py) selects a name and schema from the [locked profiles](../review/profiles.toml). For a project, the selected schema indexes a fixed [host decoder table](../tools/project_files.py). No submitted name can load a Python module. A profile can provide a standalone driver, a project entry point or both. The observation and project drivers report the library they import and the contract declaration used in their goal builder. The launcher checks both against the selected entry. A homogeneous observation verification uses [ObservationMain](../language/ObservationMain.lean). An observation project binds its decoder and linker in [ProjectMain](../language/ProjectMain.lean). A [codebook project](../language/CodebookMain.lean) selects a table decoder and encoder guarantees through the same interface. The [project driver](../language/ProjectDriver.lean) owns the kernel, module table, independent selection and type recording across profiles. Registered challenges, Wasm, sampling and mixed controls use [Main](../language/Main.lean). They share the assembler, closed judgments and [replay policy](../audit/Replay.lean).
2. The launcher [captures](../tools/project_files.py) the root questions and a read scope. An exact list also fixes the module order. A permission set allows any approved names in dependency order. The loader validates the whole manifest against that selection before opening a sibling source. The [packet](../tools/project_packet.py) binds both reviewer choices and the actual ordered project. A [Lean decoder](../language/ObservationGoal.lean) builds each external observation target from the selected text. The host compares the result and canonical bytes against its own decoder. The [affine frontend](../language/AffineProof.lean) still elaborates the source independently.
3. The [module table](../audit/Modules.lean) records public names and their checked steps. The [shared linker](../language/Linking.lean) resolves a provider and label, asks the selected profile for the judgment at the local subject and checks exact agreement before returning an application. An accepted module can publish only steps from its own derivation. The table has no observation types. The [observation linker](../language/Project.lean) attaches the projection data and constructs the consumer's requested `Raw` type. Consumers re-establish their own bridges and joins. The driver separates the type of an export from the type of a proposed calculation. For codebooks and [relative addresses](ADDRESS.md) a checked step suffices. These profiles have no proposal constructors. The common driver handles order, single claims, local proofs and publication. Address-specific cut checks live in [the adapter](../adapters/qristal/Address.lean).
4. The driver first encodes the goal and step judgments for comparison. The current format admits natural literals, constants whose names round-trip and whose universe levels are all zero, and applications of these expressions. A [test driver](../tests/ProjectTypes.lean) wraps a valid proposition in a `let`. This form fails before any kernel work, blocks both imports and leaves the independent subgraphs usable. Extending this format requires a new translation check. The audit layer sees an immutable Lean environment and a sequence of assemblies. For each one, follow dependencies through the **expanded** types, terms and side conditions before sharing. Check the policy over that entire closure. Extend the graph's kernel with missing declarations. A fresh theorem name for a checked expression lets a later proof refer to it. Check each use at its requested type. Publish the extended kernel and names only on module success. Discard the graph at request end.
5. The [report checker](../tools/project_report.py) compares the echo, selected roots, ordered steps, exports and imported evidence. Each proof edge records the provider, exported label and local `subject`. Reachability runs backwards from the reviewer roots. A [packet](../tools/project_packet.py) binds the resulting graph. An offline audit reconstructs every module in isolation with imported terms inlined, then compares all bytes.

[A profile-independent test](../tests/Graph.lean) builds `True` and then `True ∧ True` across the table. It exercises refusal, private steps, duplicate publication, altered types, policy and side conditions with three replay strategies. The [publication theorem](../audit/Modules.lean) covers every successful table extension, for any export data type. It proves that earlier names keep their resolutions and a failed module makes every label unavailable. Acceptance preserves the entire ordered export list and each exported step comes from the checked module. This theorem takes the module verdict as input. It leaves kernel checking and interpretation of the source to separate tests. The graph test replays this theorem in a fresh kernel.

The [observation adapter](../language/ProjectionGroup.lean) also supports a conjunction of exported facts with separate epochs. Its [parameterized translation proof](../experiments/projects/Readback.lean) identifies the exact data in each projection and contract expression. For the [codebook profile](CODEBOOK.md), three different objects matter. The table and reader question come from independent data. The proposition is a Lean expression built from them. The proof supplies the table check and the requested witnesses. [Expression tests](../experiments/projects/TableReadback.lean) recover the table and question from the actual terms. [A separate equivalence](../experiments/projects/Decisions.lean) relates the existence of bounded witnesses passing the checks to the meaning of the typed contract. The parser and the observations made by a program remain outside both arguments.

The [study](../experiments/projects/README.md) also runs the checker with declaration sharing alone, without a previous recipe and without any sharing. The proof calculus and Core have no project names, profile dispatch, file IO or session lifetimes.

### From saved source to fresh evidence

The development workflow separates three inputs. The author keeps an interpretation, the collector supplies observations, and the recipient supplies a question. During [refresh](REPAIR.md#keep-the-contract-and-revise-the-facts), the earlier source must agree with its earlier question. Only epoch and equation occurrences can change. The editor stages them against the saved bytes, then asks Lean to elaborate the resulting source. Review a changed branch identity, output field or answer separately.

The [obligation graph](../repair/graph.py) projects Lean's [assembled applications](../audit/Assemble.lean) into a per-document view. Each premise keeps its position, required judgment, argument, match state and provider ordinal if present. Source occurrences include repeated rows and lookups beyond a failed prefix. This supports two different uses.

- [Repair](../repair/change.py) follows consumers and proposes evidence against current inputs. A source reference beyond the assembled prefix can locate an edit. It cannot establish a premise.
- [Project analysis](../repair/exports.py) traces consumed labels through earlier reported exports. A stable local projection requires a supported complete shape, matching derivation, checked witness and combinations, and equal dependency records. Unknowns require renewed review. Inter-module type matching stays with the Lean linker.

The CLI, editor server and tests use that same projection. The [differential checks](../tests/test_obligations.py) compare ordered applications to a fresh verifier report. The projection is outside the reviewed verifier. On receipt [replay](../audit/Replay.lean) builds a new graph of checked steps, including the selected dependencies, even when a forecast would leave one unchanged. A [local build](PREPARATION.md) can save compilation across invocations. No saved analysis graph, digest or explanation is an input to kernel approval.

### One decision for each change

The first question is **what may be selected independently**. An [observation](../language/ObservationGoal.lean) fixes the allowed inputs and the field a recipient wants to recover. The [change rule](../language/Change.lean) can also ask whether a specific answer fails, whether two answers occur, whether there is no possible input, or whether a recovered answer follows from another model. The question includes both models for the last case. A sender may choose how to support that question. Only the reviewer can choose a different one.

| Boundary | Permitted input | Effect |
| --- | --- | --- |
| [Producer](../repair/change.py) | Old and current data, a candidate witness, an optional earlier derivation | Suggest unchanged evidence, a new proof, a substitution or an objection. May abstain |
| [Interpretation](../library/binary/Decision.lean) | Selected kind, ordered branches and reading | Fix a closed proposition independently of the evidence |
| [Proof construction](../language/Change.lean) | Selected proposition and bounded data | For substitution, check the original argument again and apply the map theorem. For objections, construct the appropriate refutation |
| [Verifier](../tools/evidence.py) | Selected request and the checked steps | Require the existing replay policy. Bind the independent questions, submitted evidence and result |
| [Recipient](AUDIT.md) | Own selection, current approved inputs and packet | Reconstruct the steps and compare the complete packet |

The [transport rule](CHANGE.md) derives a new fact inside a single verification. It has no stored theorem handles. The earlier source is data. Both old and new terms must type-check in the current environment. A [previous project packet](PROJECTS.md) has a different use. It may suggest calculation inputs when a matching export is rebuilt. No module imports a prior decision. [The address integration](EXTENDING.md#what-the-address-cost) measures the cost of a new interpretation outside both mechanisms.

### Repository layout

```text
Entalith/Core/  Claims, bridges and rules built on Lean Init
encoding/       Target-independent byte operations and uniqueness proofs
library/        Projections, codebooks, certificates, protocols, Wasm, bounds, search and sampling
adapters/       Qristal-specific net flow, balance and witness checking
review/         Reviewer-owned models, goals, source digests (inputs.toml) and rule tables
proofs/         Theorems for the models in review/, independent of the plan parser
audit/          Legacy plan grammar, reviewed specialization, assembly and kernel replay
language/       Contract grammar, typed applications, analysis, expansion and diagnostics
bin/entalith    Public command line for contracts and analysis
bin/entalith-lsp  Explicit analysis preparation and local stdio server
bin/entalith-repair  Advisory CLI for previews and new source copies
bin/entalith-explain  Fresh source or packet checks followed by advisory attribution
bin/entalith-prepared  Experimental verification with reviewer-built imports
preparation/    Local installation binding, immutable capture and fresh replay
bin/entalith-search  Optional source generator for sampling decisions
producer/       Drafting algorithms outside the approval path
repair/         Proof edits, optional row reduction and independent checks of candidate digits
server/         Document sessions, navigation, saved selections and result delivery
editors/        VS Code and Neovim adapters and standalone syntax rules
tools/          Staging, reviewer input decoder, bundle handling, plan launcher and test runner
goals/          Independent mathematical inputs for authored contract examples
contracts/      Candidate contracts and proofs, including open and stale cases
examples/       Candidate .ent derivations (19 public cases, including open and conflict plans)
tests/          Core counterexamples, policy controls and end-to-end replay tests
experiments/    Reproducible finite-model, Rust MIR/Wasm, Why3 and Loom research studies
```

The [layer test](../tests/test_replay.py) compares every local Lean header in the eight implementation directories with the lock and the launcher's view of its imports. [Lean's parser](../tests/Imports.lean) reads the headers without loading upstream modules. Core depends only on itself and Init. Library modules cannot import adapters, upstream declarations, review models or application proofs. The Qristal adapter may import upstream modules and shared libraries. Its declarations remain part of any proof using them. Review models cannot import proofs. The auditor can use Lean, its standard library and the shared byte encoding but cannot import a target. The contract frontend can import the common auditor and mathematical libraries. It cannot depend directly on application proofs or review models. Proofs have no dependency on either reader or the auditor. An [import test](../tests/test_replay.py) also compares the Python drivers’ local imports with the declared dependency graph. Both the analysis adapter and the session store can use the common build code. Neither depends on the packet writer. These checks constrain source organization. The fresh kernel separately checks proof dependencies.

### Editor and verifier

Editing and reviewing have different inputs. An open buffer can lack a premise, a terminator or even a readable header. A verified submission must have an independently selected goal and all required evidence.

```text
buffer ──► full text ──► Lean scan and strict assembly ──► analysis and navigation
  │
  └── explicit saved selection + goal + optional files
                 │
                 ▼
          immutable capture ──► fresh CLI process ──► portable report and optional packet
                 │                                           │
                 └────► compare live inputs and request ◄────┘
                                   │
                                   ▼
                       one scoped response or discard
```

[Preparation](../tools/frontend.py) installs the analysis modules and a closed catalogue from the review. The [Lean service](../language/Service.lean) receives data over a serialized channel. The CLI can use the same channel for `analyze`. The [document manager](../server/documents.py) coalesces complete replacements and discards analysis for obsolete versions. [Navigation](../server/navigation.py) maps source ranges to UTF-16. Matching a checked step requires the same label, rule, theorem, arguments, result, generated flag and span at its derivation position. A branch certificate can name two steps at one span.

The [analysis queue](../server/scheduler.py) holds at most one pending entry per document lifetime and one for a repair preview, plus the active call. A newer full replacement retains the pending position. A waiting query promotes its job in order of foreground arrival. After four overtakes, the oldest pending entry runs. For a continuously pending key, at most [160 other starts](../experiments/session/README.md#how-long-can-a-pending-key-wait) precede service under the queue model. Progress of the worker itself is assumed. This gives no wall-clock bound. The worker sends token triples, the host restores row numbers and the same public views serve all consumers. Lean supplies the completion menus, including partial blocks.

Preview and verification use separate slots. For a registered program, the preview can launch a concurrent type check on its own snapshot. Only the verifier can issue a packet. A cancelled waiter leaves the owner of an active analysis call to drain the reply. A dead worker instead invalidates views, offers and result tickets from that generation. A mismatched save revokes synchronization until a newer complete replacement or reopen. Cancellation and reply delivery check the pending request identity even when a numeric ID is recycled. The [test controls](../tests/test_scheduler.py) and [client runs](../experiments/session/README.md#two-open-buffers) cover distinct failure schedules.

On explicit request the [runner](../server/submission.py) captures the saved source, selected goal, optional image or packet, approved imports and installed review. It copies submitted bytes into a private directory. A separate process invokes the ordinary CLI. The runner compares the goal, [proof inputs](AUDIT.md#identify-a-submission), verdict, image origin and packet digest when present. A launcher refusal after input capture identifies the supplied bytes, including a mismatched image or audit packet. The runner also checks that such a refusal carries no proof or comparison result. No view, diagnostic, cached proof or editing identity is an input to kernel replay.

The [session](../server/session.py) tracks the URI, open lifetime, revision, analysis worker generation, request ID, command and capture identity. A new request or invalidation retires the old [ticket](../server/lifetime.py). A background task samples input file identities, sizes and modification and status-change times every 200 ms. Delivery and a new hover repeat the content checks. The server checks the live worker, current request and ticket before publishing a result or creating a new output file. Success notifications describe a historical snapshot. Already rendered text and packets are outside the server's control.

The [delivery model](../experiments/editor/Delivery.lean) assumes that invalidations and observations reach the ledger. It cannot prove detection of every transient filesystem change, event ordering in an editor or isolation from hostile local writers. The [client study](../experiments/editor/README.md) tests specific schedules. Neither the server nor either client is imported by Core, required to interpret a packet or included in the proof input lock. Use a trusted installation for the interface and replay independently for the assurance decision.

### Repair boundary

[Typed choices](../language/Obligations.lean) come from the reviewed Lean environment. At the first blocked application or the final assembled root the analyzer compares result expressions, earlier proofs and each possible provider. [The planner](../repair/reviewed.py) reuses matching labels, introduces missing evidence and traces dependencies backwards from `conclude`. It can drop exactly those steps no longer reachable after a route change. A replaced leaf can keep its name only when a single use depends on it. Branch identity, order and the projection stage of an affine certificate come from strict elaboration and the [independent model](../tools/goals.py).

[The edit service](../repair/service.py) requires a captured selection. It copies untouched spans, checks old bytes and reassembles each proposed source against the same independent request. A separate [digit check](../repair/affine.py) runs on generated affine evidence. It also reevaluates concrete inputs before reporting conflicting outputs. An explicit agreement can grow at the end. The service checks that the earlier claims, certificate headers and arguments survive, and that the new claims consume the added certificates. A registered program candidate additionally needs the ordinary image comparison. Neither editor nor producer can extend the rule table. Core, proof replay and packet reconstruction have no dependency on the repair service.

The [conflict trace](../experiments/maintenance/DIAGNOSIS.md) joins the locally checked previous certificate to the current pair inside one preview. It annotates only the impact report. A recipient can reproduce the conflict with the current question and two samples even without the earlier certificate.

For a scheduled sample, the [same transition](../library/search/Retention.lean) identifies a unique survivor list after a retention error. The [advisory analyzer](../language/SamplingReport.lean) retries that event and the rest of the schedule against the selected image and goal. The [text check](../repair/sampling.py) preserves both sides of that one field, the earlier events and the current ticket. No repair adds an observation or spends a new reservation. The replay verifier relies on the checked schedule itself.

The local [CLI](../bin/entalith-repair) recomputes a preview for a chosen ID and writes only an exclusive source copy. The [server](../server/session.py) returns diffs and a one-use offer scoped to its document and ticket. It accepts only a proposal ID and the offer for that revision. Before resolving it rechecks the captured inputs and worker. Clients also observe the watched file identities at preview and delivery and check both text digests. A confirmed buffer change still requires a separate save and ordinary verification. [The preservation model](../experiments/repair/README.md#what-is-proved) assumes correct classification and observed invalidations. File sampling cannot rule out all races.

[Project forecasts](../repair/project.py) are advisory too. The CLI and [editor](../server/impact.py) capture selected roots, manifest and authorized sources. They compare the old and new records and follow the current import edges to flag modules and surface unknowns. An explicit replay uses the ordinary project command on a separate snapshot. It receives neither the forecast nor the prior evidence. Compare the observed statements, derivations and failures with the recorded prediction. Discard a stale view even if the changed file is a sibling. The output cannot replace an audit.

## Three connections

1. **Statement.** The theorem must express the reviewed contract. Compare the elaborated declaration and its definitions. A changed helper can silently change an unchanged theorem statement.
2. **Implementation.** Identify exactly which source model, extraction, or compiled bytes satisfy the contract. A source proof needs a justified link to the source. An artifact proof needs decoding, initialization and invocation semantics.
3. **Result.** The checker must have consumed the same observations, branch, witness and output as the caller. A valid certificate for a different exposure is unusable without a transfer proof.

The [memory mutation](MEASUREMENTS.md#field-multiplication) illustrates why even the second connection needs an initial-state condition. The [two-branch experiment](MEASUREMENTS.md#branch-agreement-and-uncertainty) illustrates why the third needs an account of unfinished work.

## Contract workflow and extension points

The [first edit sequence](../experiments/authoring/README.md) changes an affine decoder and checks the affected guarantee without a foundational edit. A general program contract needs more interpretation and execution rules. The [Why3 and Loom studies](COMPARISON.md) motivate one common operation, **turning a claim into sufficient obligations with a checked way back**.

```text
reviewed purpose + definitions + target + policy    held separately by reviewer
                       |
.ent -> typed statement + source map ---- compare with reviewed challenge
                       |
             root goal in Lean
                       |
       transformations -> residual goals -> candidate evidence
             |                  |                  |
             +------- reconstruct the root <-------+
                                |
             inspect actual dependencies and compare again
                                |
             report scope, assumptions and policy decision
```

Search can fail, race or use a different solver without changing a goal. An audit starts with the independent challenge and a proposed derivation. It reconstructs each reachable step, checks the root and enforces the selected policy without running the search engine. Only then may it authorize that exact conclusion. The human review of intended meaning, including sensor assumptions, remains explicit.

### Interfaces and allowed dependencies

| Responsibility | Consumes and returns | Invariant |
| --- | --- | --- |
| Core in Lean Init | Typed propositions, implication, restriction, composition and transfer | Imports no parser, solver, target or application |
| Semantic libraries | Core plus an explicit domain model, returning laws and checked rules | Each law names its subject and interpretation. No CLI decisions in a proof |
| Frontend | Restricted source and approved signatures to a typed goal, import obligations and source map | No implicit choice of semantics, hidden imports or weakening by proof hints |
| Planner and optional search backends | A goal to alternative derivations, candidate leaves and diagnostics | May be discarded completely after packaging |
| Replay | Approved environment, challenge and a bounded derivation to a reconstructed theorem or error | Resolve references afresh. Every rule and checked witness is applied at its actual type |
| Policy and CLI | Theorem, dependency audit, scope, target and policy to a decision and explanation | No authority to manufacture a theorem or hide an assumption |

Arrows into Core are imports by its consumers. The execution model for a target belongs in its library. Keep dependencies on an application in an integration module. The reviewed graph states its goal directly with the upstream definitions, independently of the net-flow adapter. Keep the total dependency closure visible. Start with these interfaces inside a small workspace, isolate the Core build and the auditor, and split packages only for real dependency boundaries.

### Rules and joins

**Reviewed declarations.** The [resolver](../audit/Resolve.lean) reads a registered theorem's signature and the [assembler](../audit/Assemble.lean) applies it to earlier proof terms in the declared premise order. The kernel checks the resulting application at the reviewed proposition. The theorem may use [`Core.Rule`](../Entalith/Core/Rule.lean) internally, as [the bounded join](../proofs/Bounded.lean) and [the certificate wrapper](../library/Certificate.lean) do. Direct theorems can use ordinary implication. There is no general proof that the assembler implements every Core combinator or that it accepts every valid proof.

**Data-dependent rules.** Both routes produce an `Application` with a list of slot names and required judgments, a conclusion, and a constructor for a Lean proof term. Each judgment carries a full expression and a display label. Only structural expression identity connects proof edges. The reviewer supplies the expected goal separately. The `factor`, `observe` and `contradiction` rules supply their own Boolean obligations. A kernel conversion check gives a local diagnostic. The proof term must still type-check at its stated proposition. `agree` constructs the proof over the actual branch list. A [proved presence index](SEMANTICS.md#public-observations) allows a branch to be impossible and still requires a feasible sample in the union. Every branch needs evidence. An independent [comparison](../experiments/authoring/Compare.lean) submits direct theorems at the same type.

**Expansion.** The optional `over branches` form determines order from the independently matched branch list. It emits the same typed applications as explicit steps. The [external producer](../experiments/authoring/propose.py) can search for certificates. Its output reenters the ordinary parser. The kernel receives no trusted producer verdict. Wider language features should reuse these boundaries. A new rule needs a definition, a reconstruction theorem, a restricted data decoder and substitution tests.

For a fixed goal G, an admissible rule supplies premises N and a Lean term of type N → G. N may be a conjunction, a dependent family or a proposition containing an existential witness. A solved leaf needs a proof of G even when the planner emits no subgoals. Multiple strategies for G are alternatives. One complete derivation suffices. A split inside a strategy must discharge every premise required by its reconstruction term. A counterexample to a sufficient premise rules out that route only. Refuting G requires evidence against G itself.

A producer may propose only a rule identifier, checked parameters and premise references. The auditor instantiates the registered rule to recover the expected premises and conclusion. Reject cycles, omitted children, wrong instantiations, out-of-scope variables and swapped witnesses. The producer cannot supply raw Lean commands. Recursive computations require an induction or loop rule with explicit hypotheses. A cyclic derivation is never an induction proof.

Keep native Lean propositions for general mathematics. Reify small executable fragments when interpretation is needed. The [exact join](../library/Join.lean) transfers a continuation over every reachable state to the expanded path obligations. The [Wasm specialization](../library/wasm/Branch.lean) retains both successful memories and failures. A missing observation invalidates a branch. The [integer comparison](../experiments/execution/README.md#branch-joins) includes memory and epoch, measures the cost of carrying the general theorem and exposes a loss of precision for a weaker summary. The separate [compiled block proof](../proofs/Product.lean) joins both early exits and fallthrough before the caller-specific continuation.

### A decision across three boundaries

Each request contains one [typed subject](../language/Elaborate.lean). A reviewed challenge can carry a file comparison. An affine subject carries a model. A trace or sampling subject pairs its own target with the actual image. The launcher compares the entire returned subject with its immutable snapshot even on failure. Adding an interpretation requires an explicit case in the frontend. The shared assembler still sees only applications, terms and conditions.

1. [Symbolic execution](../library/wasm/Linear.lean) recovers two affine forms under a bitwise AND. It proves the result for arbitrary Wasm words and memory without referring to the sampler. [`Program`](../library/sampling/Program.lean) checks the coefficients and relates this result on calibrated inputs to a rounded mean. [Error composition and a test for multiples](../library/Quantitative.lean) are independent of the program. [The sampler](../library/sampling/Mean.lean) supplies the scaling, a return stride and a proof that every actual hit survives. A witnessed result requires an actual hit. A missing common multiple can eliminate work.
2. [`Space`](../library/search/Frontier.lean) supplies a list, IDs, result function, acceptance predicate, one-sided screen and public projection. It has no Wasm dependency. The [controller](../library/search/Scheduler.lean) knows only tickets and control events. [`step`](../library/search/Machine.lean) commits a reservation change and a frontier update together. Its simulation and preservation theorems require a proof that every hit passes the screen.
3. The [integration](../library/sampling/Contract.lean) proves both screen soundness and a two-way equivalence between exact hits and feasible program observations. The [terms](../language/SamplingTerms.lean) connect `Ready` and `Recorded` to `Evidence` at the same scene and schedule. Only `resolve` drops the schedule when deriving the external `Contract`. The competing `exclude` rule derives it directly from `Ready` and an exact test.

The [executable producer](../producer/Search.lean) and [explanations](../language/SamplingReport.lean) use the same transition as proof replay. Neither the producer's branch decisions nor the display strings are a premise of a theorem. The verifier reconstructs the event list, checks it from the initial state and checks the connected proof. The [independent proof and target mutations](../tests/SamplingReplay.lean) guard the translation. The [small transition oracle](../tests/search_oracle.py) supplies an independent test of the shared executable behavior.

Changing the instruction order or mask can reuse the implementation theorem when the normalized expressions meet the same conditions. New arithmetic outside that class requires a new execution link. A different error model also needs its own screening theorem. A new scheduling policy needs its own simulation and coverage proof. A different exploration order or an additional user-supplied population can reuse the existing rules if it fits the current domain. [The sensor example](../experiments/sampling/README.md#transfer-to-a-sensor) changes the exported program, mask, data and owner while retaining the same calibrated result.

### Composing state changes

**Implemented for a single ABI.** [An interface](../library/wasm/Contract.lean) fixes an export, initial layout, ready predicate and postcondition over input and output states. `verify` lifts a local condition through the evaluation theorem. `compose` uses the first actual result and state, requires stability across the host change, and applies the second call rule at the resulting state. `link` establishes the byte and initialization contract. Together these rules handle [both field wrappers](TARGET.md#two-calls) without changing Core.

The [trace relation](../library/wasm/Trace.lean) serves a separate purpose. It starts from the specified bytes and a new instance. It records observations of memory before or after calls, including traps. Typed events cannot turn exhaustion into a trap. The [checkpoint law](../library/wasm/Resume.lean) justifies reuse when an exact prefix still applies. It never supplies a new root without verification. The profile checks the operation limit separately from the proposition. The first unregistered [Rust edit](../experiments/status/README.md) exercises the distinction between a file mismatch and an execution mismatch.

### Two paths through one interface

| Step | Recovery | Wasm product |
| --- | --- | --- |
| Reviewed goal | A feasible explanation exists and every feasible explanation yields p | All allowed calls terminate normally with the specified byte |
| Library interpretation | Feasibility, observation identity, output equivalence and parser | Module, ABI, state, effects, return, trap and divergence |
| Generate work | Realize one witness and cover all branches, or exclude a rival directly | Establish decoding, initialization, permitted prestate and a local execution rule |
| Reconstruct | Apply the appropriate [uniqueness rule](SEMANTICS.md#two-derivations-of-the-same-result) | Derive the invocation contract using the representation and arithmetic lemmas |
| Refuse a shortcut | A stale witness or an unexamined branch without a sufficient summary | A correct lookup table at installation with no proof at invocation |

Execution libraries may generate weakest preconditions locally. Each must specify the interpretation of choice, exception handling, termination and state changes. A proof of the generated condition needs a soundness theorem relating it to that library's operational semantics. Execution coverage and feasible-world coverage have different quantifiers. A relation connecting the two is a separate obligation. No single instruction language is required across all targets.

### What can change independently

Keep three kinds of records. Use versioned encodings and store full objects for comparison. Digests locate candidates. Exact equality of reviewed objects or checked transport justifies reuse.

1. **Statement and subject.** Include the closed proposition, transitive semantic definitions, assumptions, interpretation, scope and subjects it actually mentions. Instantiate abstract laws as goals unless the independent challenge explicitly retains them. Use a conservative invalidation rule for unknown dependencies.
2. **Derivation.** Record rule versions, actual substitutions, ordered premise references, witness data, proof references, checkers and environment. Separate the search history, source spans and timing. Trace from the selected root to compute the dependencies actually used.
3. **Decision.** Bind the result to the independently selected challenge, approved environment, target, policy and audited derivation. Check a fresh invocation identity when claiming a particular result. Never inherit approval from a previous run.

| Change | Reuse candidate | Mandatory work |
| --- | --- | --- |
| Permute rows, including repeats | Satisfied witness and combinations indexed by occurrence | Map both sides of each equation, check any missing rows and verify the final combination |
| Restrict allowed inputs | Earlier agreement on a covering set | Prove coverage, unchanged reading and current existence |
| Extend or partially overlap inputs | Agreement for the covered part | Prove every additional case and separately exhibit a witness |
| Re-encode a reading | Earlier theorem and a possible substitution | Prove the [change relation](SEMANTICS.md#when-a-guarantee-survives) on every relevant input |
| Reformat or move source | Unchanged closed statements | Rebuild locations and compare elaboration |
| Replace a proof tactic | Same proposition and unrelated proofs | Replay the replacement and audit transitive axioms |
| Change an imported helper or error handler | Independent arithmetic | Re-elaborate dependents, compare meaning and reapprove affected roots |
| Change binary, ABI or memory premise | Generic field lemma | Rebuild affected execution links and call evidence |
| Replace a sampling screen | Program semantics and review goal | Replay every retained list and decision under the newly selected bound |
| Change the reservation budget | External proposition and valid program proof | New review input identity. Recheck the credit ledger on the scheduled route |
| New exposure, same payload | Parser theorem | Re-establish observation identity and feasible cover |
| Tighten axiom policy | Candidate proofs | Re-evaluate dependency closures and decisions |
| Unknown schema, missing environment or toolchain change | Reviewed intent and source material | Fail closed and perform a supported migration or clean replay |

**Coverage in 0.9.** [Substitution and objection controls](VALIDATION.md#change-controls) exercise the first four rows with finite inputs and general theorems. [Project changes](VALIDATION.md#project-controls) exercise source, proof and dependency edits. [Component traces](../tests/test_components.py), [scheduling](VALIDATION.md#sampling-controls), [earlier captures](QRISTAL.md) and [policy tests](VALIDATION.md#kernel-controls) cover specific instances of the other rows. Only the measured project edits have a forecast scored against a complete replay for every module. No aggregate miss rate over the matrix is known. S21 requires the full comparison.

**Development comparison.** The [prepared verifier trials](../experiments/handoff/MATRIX.md) use concrete edits from each row. They measure the consequences of restoring approved imports while still replaying every proof. [Project forecasts](PROJECTS.md#predict-an-edit) score a different decision, namely which clients might be affected by a changed export.

Track attempted and detached proofs for repair. A similar goal may suggest a script. Compare incremental results against a fresh audit with caches removed after every controlled edit. A release bundle needs a schema version, root, definitions, target manifest, rules, proof data, dependencies, environment lock and an assumption report. Trusted policy and challenge inputs come from outside the bundle.

The [continuation study](REUSE.md#a-proof-that-can-travel) checks how a theorem about a prefix or an earlier observation can support a new proof. The [six records](REUSE.md#six-records-with-different-lifetimes) distinguish these three logical identities from build products, source maps and one-use delivery tickets.

## Policies

| Profile | Required evidence |
| --- | --- |
| strict-constructive | Kernel replay or a proved checker with an authenticated application, allowing only propext and Quot.sound as logical axioms |
| strict-classical | The same checks with a separately approved classical axiom policy |
| external | Explicit external dependencies, tool versions, assumptions and scope |
| advisory | Tests, hypotheses, incomplete results and candidate counterexamples |

Only the first profile is implemented. Its name denotes an allowlist. It does not promise computational content for every theorem. Separate theorem dependencies from package imports and build-time execution. Pin policy and challenges outside the candidate bundle. See [the security policy](../SECURITY.md).

## Proof obligations

| ID | Rule | Current evidence |
| --- | --- | --- |
| M1 | Compose implications under explicit assumptions | [Entails.trans and entailment_sound](../Entalith/Core/Claim.lean), used for scope in the split |
| M2 | Transfer guarantees through a covering, preserving relation | [Bridge.trans and bridge_sound](../Entalith/Core/Bridge.lean), exercised by the graph transfer |
| M3 | Prove soundness for each witness checker | [Three GF(2) theorems](SEMANTICS.md#binary-certificates) at arbitrary dimensions and [net flow](../adapters/qristal/FlowCertificate.lean) with a complete vertex enumeration |
| M4 | Restrict scope and discharge assumptions explicitly | [Restriction and discharge](CORE.md#checked-interfaces) proved. [Closed specialization](LANGUAGE.md#reviewed-specializations) and [authored observations](SEMANTICS.md#public-observations) implemented. Arbitrary user substitutions remain open |
| M5 | Derive an execution contract from generated conditions | [Evaluator correspondence](TARGET.md#evaluation-and-traps), finite trace reconstruction and discharge of universal call conditions for the fragment |
| M6 | Compose quantitative bounds on a common domain | [Directional composition](SEMANTICS.md#a-bound-in-eighths-of-a-code) for a calibrated fixed-point sampler, including sharp limits. IEEE arithmetic open |
| M7 | Preserve feasible-world coverage through search | [Coverage](SEMANTICS.md#coverage-at-a-pause) through split, witness, exact prune, narrowing, cancellation, pause and resume on the finite queue |
| M8 | Simulate concrete transitions and preserve safety | [Controller simulation](SEMANTICS.md#the-reservation-invariant) for the executable single-lease scheduler and [two-job safety](SEMANTICS.md#publication-safety) in the earlier model. Host concurrency open |
| M9 | Connect exact bytes and permitted prestates to invocation behavior | [Two compiled images](TARGET.md#two-calls), [sampled observations](SEMANTICS.md#from-bytes-to-possible-worlds) and independently selected finite traces under the specified ABI. Compiler and production caller open |

## First artifact contract

[Product.Contract](../review/Product.lean) binds a pinned image to a valid instantiation and every permitted later call. For each pair of i32 inputs it requires normal return, unchanged memory and the product of the low bytes modulo 0x11D. The [plan](../examples/product.ent) separates bounds, table integrity and arithmetic so that each can fail independently. Repeated calls must still meet the precondition after any host write.

The [machine](../library/wasm/Machine.lean) now also models XOR and byte stores. [The full fragment](TARGET.md#supported-binary-grammar) specifies the limits. The read-only claim keeps its original formulation. [New contracts](../review/Invocation.lean) require page-sized prestates and a proved normal result for two calls separated by a permitted change. Their observable effects differ. Both use one block summary and share arithmetic and layout lemmas.
