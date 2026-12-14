# Verification architecture

The [0.0.5 prototype](REPLAY.md) combines registered theorems at independently chosen goals. Each target owns its interpretation. The same auditor checks direct proofs, specialized certificates, a finite protocol and a [compiled product](TARGET.md). User-written contracts, a general execution library and portable offline bundles remain proposed.

## Implemented boundary

```text
reviewer selects challenge + source lock
                   |
      collect statement dependencies
                   |
      optional image equality in a fresh kernel <--- file bytes
                   |
      parse plan and assemble typed steps <---------- .ent plan
                   |
      trace types, arguments, bodies and axiom paths
                   |
      fresh kernel checks steps and root
                   |
      scoped result or first blocking issue
```

| Component | Responsibility |
| --- | --- |
| [Core](CORE.md) | Claims and their implications, bridges and reconstruction. Only Lean's implicit Init and local Core modules enter the library |
| [Encoding](../encoding/Octets.lean) | One checked byte representation for the auditor, decoder and table reads. Depends only on Init |
| [Projection](../library/Projection.lean) and [intervals](../library/Intervals.lean) | Domain laws independent of the application and its checkout |
| [Qristal flow](../adapters/qristal/Flow.lean) | A separate integration layer relates a mathematical net flow to the upstream balance predicate |
| [Binary](../library/binary/Certificates.lean), [flow](../adapters/qristal/FlowCertificate.lean) and [invariants](../library/Protocol.lean) | Sound checks over separate models. The first two instantiate [one certificate rule](../library/Certificate.lean). The third discharges safety by induction |
| [Wasm](../library/wasm/Machine.lean) and [polynomials](../library/Polynomial.lean) | Executable instructions and arithmetic with independent meanings. The [product proof](../proofs/Product.lean) connects them through the actual table |
| [Review](../review/challenges.toml) | Independently selected roots, models, rule names and scope. [Proofs](../proofs/Reader.lean) supply the registered theorems |
| [Launcher](../tools/replay.py) | Match the source digests and Lean revision, build required modules from reviewed bytes and pass a request to Lean |
| [Plan reader](../audit/Plan.lean) and [assembler](../audit/Assemble.lean) | Read a bounded acyclic plan. [Resolve](../audit/Resolve.lean) typed data arguments and instantiated laws, then apply theorems at named propositions. A failed step retains its well-typed prefix |
| [Kernel interface](../audit/Kernel.lean) | Follow declaration dependencies, inspect axioms, replay into an empty kernel and check an expression at a supplied proposition. A supplied image adds an equality check against a definition reachable from the statement. No plan grammar or application types |
| [Coordinator](../audit/Main.lean) | Select the independent root, apply policy, check the prefix and any complete proof, and return diagnostics |

Build dependencies and proof dependencies differ. The launcher checks the whole local lock on each run. The audit traverses the goal, applied rules, arguments and their laws. For opaque declarations it also checks the [partial implementation flag](../SECURITY.md#current-replay-boundary) in the pinned environment. The first is deliberately conservative. The second exposes the assumptions behind a particular result. Neither enables incremental reuse today. See the [negative controls](VALIDATION.md#failure-controls).

### Repository layout

```text
Entalith/Core/  Claims, bridges and rules built on Lean Init
encoding/       Target-independent byte operations and uniqueness proofs
library/        Projection laws, binary certificates, protocols, Wasm and arithmetic
adapters/       Qristal-specific net flow, balance and witness checking
review/         Reviewer-owned models, goals, source digests (inputs.toml) and rule tables
proofs/         Theorems for the models in review/, independent of the plan parser
audit/          Data-only .ent reader, specialization, assembly, dependency traversal and kernel replay
tools/          Isolated staging launcher (replay.py) and local test runner (check.sh)
examples/       Candidate .ent derivations (19 public cases, including open and conflict plans)
tests/          Core counterexamples, policy controls and end-to-end replay tests
experiments/    Reproducible finite-model, Rust MIR/Wasm, Why3 and Loom research studies
```

The [layer test](../tests/test_replay.py) compares every local Lean header in the seven implementation directories with the lock and the launcher's view of its imports. [Lean's parser](../tests/Imports.lean) reads the headers without loading upstream modules. Core depends only on itself and Init. Library modules cannot import adapters, upstream declarations, review models or application proofs. The Qristal adapter may import upstream modules and shared libraries. Its declarations remain part of any proof using them. Review models cannot import proofs. The auditor can use Lean, its standard library and the shared byte encoding but cannot import a target. Proofs have no dependency on the auditor. These checks constrain source organization. The fresh kernel separately checks proof dependencies.

## Three connections

1. **Statement.** The theorem must express the reviewed contract. Compare the elaborated declaration and its definitions. A changed helper can silently change an unchanged theorem statement.
2. **Implementation.** Identify exactly which source model, extraction, or compiled bytes satisfy the contract. A source proof needs a justified link to the source. An artifact proof needs decoding, initialization and invocation semantics.
3. **Result.** The checker must have consumed the same observations, branch, witness and output as the caller. A valid certificate for a different exposure is unusable without a transfer proof.

The [memory mutation](MEASUREMENTS.md#field-multiplication) illustrates why even the second connection needs an initial-state condition. The [two-branch experiment](MEASUREMENTS.md#branch-agreement-and-uncertainty) illustrates why the third needs an account of unfinished work.

## Proposed contract workflow

The intended product is an independent language for composing evidence about existing programs. Its first user must be able to replace a parser, discover which guarantees need work and check the new result without editing the proof engine. The [Why3 and Loom studies](COMPARISON.md) motivate one common operation, **turning a claim into sufficient obligations with a checked way back**.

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
| Core in Lean/Std | Typed propositions, implication, restriction, composition and transfer | Imports no parser, solver, target or application |
| Semantic libraries | Core plus an explicit domain model, returning laws and checked rules | Each law names its subject and interpretation. No CLI decisions in a proof |
| Frontend | Restricted source and approved signatures to a typed goal, import obligations and source map | No implicit choice of semantics, hidden imports or weakening by proof hints |
| Planner and optional search backends | A goal to alternative derivations, candidate leaves and diagnostics | May be discarded completely after packaging |
| Replay | Approved environment, challenge and a bounded derivation to a reconstructed theorem or error | Resolve references afresh. Every rule and checked witness is applied at its actual type |
| Policy and CLI | Theorem, dependency audit, scope, target and policy to a decision and explanation | No authority to manufacture a theorem or hide an assumption |

Arrows into Core are imports by its consumers. The execution model for a target belongs in its library. Keep dependencies on an application in an integration module. The reviewed graph states its goal directly with the upstream definitions, independently of the net-flow adapter. Keep the total dependency closure visible. Start with these interfaces inside a small workspace, isolate the Core build and the auditor, and split packages only for real dependency boundaries.

### Rules and joins

**Implemented in 0.0.5.** The [resolver](../audit/Resolve.lean) reads a registered theorem's signature and the [assembler](../audit/Assemble.lean) applies it to earlier proof terms in the declared premise order. The kernel checks the resulting application at the reviewed proposition. The theorem may use [`Core.Rule`](../Entalith/Core/Rule.lean) internally, as [the bounded join](../proofs/Bounded.lean) and [the certificate wrapper](../library/Certificate.lean) do. Direct theorems can use ordinary implication. There is no general proof that the assembler implements every Core combinator or that it accepts every valid proof.

For a fixed goal G, an admissible rule supplies premises N and a Lean term of type N → G. N may be a conjunction, a dependent family or a proposition containing an existential witness. A solved leaf needs a proof of G even when the planner emits no subgoals. Multiple strategies for G are alternatives. One complete derivation suffices. A split inside a strategy must discharge every premise required by its reconstruction term. A counterexample to a sufficient premise rules out that route only. Refuting G requires evidence against G itself.

A producer may propose only a rule identifier, checked parameters and premise references. The auditor instantiates the registered rule to recover the expected premises and conclusion. Reject cycles, omitted children, wrong instantiations, out-of-scope variables and swapped witnesses. The producer cannot supply raw Lean commands. Recursive computations require an induction or loop rule with explicit hypotheses. A cyclic derivation is never an induction proof.

Keep native Lean propositions for general mathematics. Reify the small executable fragments needed for interpretation or checking. Share a continuation at a branch join by proving that each predecessor satisfies a common relation, then proving the continuation under that relation. Include captured parameters, memory and epoch. If abstraction loses a fact, refine the summary or try another derivation. Compare printed size, unique nodes, hypotheses, replay and lost decisions against direct expansion.

### Composing state changes

**Proposed for 0.2.** A [claim](CORE.md#checked-interfaces) can quantify over an invocation with a prestate. It supplies no frame condition or rule for passing the resulting memory to another invocation. For M5 and M9, define an execution relation in the target library over the prestate, arguments and observed outcome. Prove that every normal return establishes the next call's precondition. Identify the regions that must stay unchanged and describe any permitted updates. Propagate traps explicitly. Exhausting a checking budget gives no evidence of a program trap or divergence.

Exercise this rule first on two [product calls](TARGET.md). An intervening growth operation must preserve the original prefix. A write inside the table requires a fresh integrity proof. A write elsewhere should be admissible from a disjointness proof. Then test the same rule on a second module with a visible effect before considering a new Core interface.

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
| Reformat or move source | Unchanged closed statements | Rebuild locations and compare elaboration |
| Replace a proof tactic | Same proposition and unrelated proofs | Replay the replacement and audit transitive axioms |
| Change an imported helper or error handler | Independent arithmetic | Re-elaborate dependents, compare meaning and reapprove affected roots |
| Change binary, ABI or memory premise | Generic field lemma | Rebuild affected execution links and call evidence |
| New exposure, same payload | Parser theorem | Re-establish observation identity and feasible cover |
| Tighten axiom policy | Candidate proofs | Re-evaluate dependency closures and decisions |
| Unknown schema, missing environment or toolchain change | Reviewed intent and source material | Fail closed and perform a supported migration or clean replay |

Track attempted and detached proofs for repair. A similar goal may suggest a script. Compare incremental results against a fresh audit with caches removed after every controlled edit. A release bundle needs a schema version, root, definitions, target manifest, rules, proof data, dependencies, environment lock and an assumption report. Trusted policy and challenge inputs come from outside the bundle.

## Policies

| Proposed profile | Required evidence |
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
| M4 | Restrict scope and discharge assumptions explicitly | [Restriction and discharge](CORE.md#checked-interfaces) proved. [Closed level-zero specialization](LANGUAGE.md#reviewed-specializations) implemented. Arbitrary user substitutions remain open |
| M5 | Derive an execution contract from generated conditions | [Product-specific execution](TARGET.md) proved by symbolic evaluation. A reusable evaluator proof or VC generator remains open |
| M6 | Compose quantitative bounds on a common domain | Proposed |
| M7 | Preserve feasible-world coverage through search | [Static decision rules and limits](SEMANTICS.md#what-the-bounds-determine) proved. Operational preservation open |
| M8 | Simulate concrete transitions and preserve safety | [Two-job safety](SEMANTICS.md#publication-safety) by induction. Simulation of actual scheduling code remains open |
| M9 | Connect exact bytes and permitted prestates to invocation behavior | [Decoding through execution](TARGET.md) proved for one compiled image. General fragment and second target open |

## First artifact contract

[Product.Contract](../review/Product.lean) binds a pinned image to a valid instantiation and every permitted later call. For each pair of i32 inputs it requires normal return, unchanged memory and the product of the low bytes modulo 0x11D. The [plan](../examples/product.ent) separates bounds, table integrity and arithmetic so that each can fail independently. Repeated calls must still meet the precondition after any host write.

The [current evaluator](../library/wasm/Machine.lean) uses i32 constants and locals, bit masking, zero tests, structured blocks, conditional branches, addition and unsigned byte loads. It distinguishes return, trap and exhaustion. The restricted [module decoder](../library/wasm/Module.lean) passes parsed sizes and the segment offset to the initializer. It excludes imports, indirect calls and unmodeled side effects. A proof for this module alone leaves the original Rust source, production application and host runtime outside its scope.
