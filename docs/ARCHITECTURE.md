# Verification architecture

**Proposed.** The repository contains studies, not an installed compiler. The [language](LANGUAGE.md) owns the meaning of a composition. Each target retains its own execution model. Lean checks the resulting mathematical statements.

## Three connections

1. **Statement.** The theorem must express the reviewed contract. Compare the elaborated declaration and its definitions. A changed helper can silently change an unchanged theorem statement.
2. **Implementation.** Identify exactly which source model, extraction, or compiled bytes satisfy the contract. A source proof needs a justified link to the source. An artifact proof needs decoding, initialization and invocation semantics.
3. **Result.** The checker must have consumed the same observations, branch, witness and output as the caller. A valid certificate for a different exposure is unusable without a transfer proof.

The [memory mutation](MEASUREMENTS.md#field-multiplication) illustrates why even the second connection needs an initial-state condition. The [two-branch experiment](MEASUREMENTS.md#branch-agreement-and-uncertainty) illustrates why the third needs an account of unfinished work.

## Components and boundaries

| Component | Owns | Boundary |
| --- | --- | --- |
| Lang and Compiler | Names, types, source locations, canonical claims and verification conditions | A restricted frontend translates the reviewed surface |
| Core | Predicates over typed subjects, implication, transport and scope | Lean and Std only, isolated from automation |
| Evidence IR and Link | Typed references, dependencies, representation relations and proof obligations | Preserve each backend's semantics and track every outstanding premise |
| Verify | Model adapters, execution semantics and domain-specific checkers | Handle a declared subset, report unsupported cases explicitly |
| Cert and CLI | Replay, diagnostics, policy and evidence bundles | Keep proof search outside final approval |

These are logical responsibilities. Start with a separately buildable Core, one experiment per boundary and a small frontend. A new package needs a concrete interface or dependency isolation requirement.

Use native Lean propositions for the general rules. Use explicit syntax and semantics for finite arithmetic, matrix witnesses and machine instructions. For each executable checker prove that accepting a given input and witness implies the intended property. A compiled implementation of that checker needs its own refinement argument.

For the evidence graph, keep a claim's semantic identifier, typed statement, domain, assumptions, dependencies, subject, source span and proof reference. A bridge adds a relation, coverage proof and preservation proof. An artifact adds a source revision, lock, compiler, flags, features, target, ABI, bytes and entry point. These records describe proofs. Serialization cannot turn a record into a theorem.

## Policies

| Proposed profile | Required evidence |
| --- | --- |
| strict-constructive | Kernel replay or a proved checker with an authenticated application, allowing only propext and Quot.sound as logical axioms |
| strict-classical | The same checks with a separately approved classical axiom policy |
| external | Explicit external dependencies, tool versions, assumptions and scope |
| advisory | Tests, hypotheses, incomplete results and candidate counterexamples |

The first name denotes an allowlist. It does not promise computational content for every theorem. Separate theorem dependencies from package imports and build-time execution. Pin policy and challenges outside the candidate bundle. See [the security policy](../SECURITY.md).

## Proof obligations

| ID | Rule | Current evidence |
| --- | --- | --- |
| M1 | Compose implications under explicit assumptions | General library open |
| M2 | Transfer guarantees through a covering, preserving relation | [Lean study](../experiments/lean/Bridge.lean) |
| M3 | Prove soundness for each witness checker | Finite controls only |
| M4 | Restrict scope and discharge assumptions explicitly | One refuted widening, general rules open |
| M5 | Derive an execution contract from generated conditions | Open |
| M6 | Compose quantitative bounds on a common domain | Proposed |
| M7 | Preserve feasible-world coverage through search | Conditional payload result checked, operational preservation open |
| M8 | Simulate concrete transitions and preserve safety | Upstream finite states checked, implementation bridge open |
| M9 | Connect exact bytes and permitted prestates to invocation behavior | Wasm comparisons only |

## First artifact contract

For a pinned product module, show decoding and validation yield the intended export and data layout. Establish a valid instantiation and prove that, for each pair of byte inputs and each allowed prestate, execution terminates without trapping and returns the product modulo 0x11D. Separate memory safety from table correctness. Prove preservation of relevant memory for repeated calls or recheck the premise each time.

A small initial evaluator needs i32 constants and locals, bit masking, zero tests, structured blocks, conditional branches, addition and unsigned byte loads. Preserve the distinction between a return, a trap and an exhausted evaluator. Keep unsupported imports, indirect calls and unmodeled side effects outside the accepted subset. A proof for this module alone leaves the original Rust source, production application and host runtime outside its scope.
