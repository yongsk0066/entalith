# Changes

## Unreleased

Development version 0.1.0 keeps the [0.0.5 plan reader](docs/REPLAY.md) and adds a separate [contract driver](docs/AUDIT.md) in the source checkout. The grammar and offline evidence format remain experimental.

- Added [authored contracts](docs/LANGUAGE.md) with explicit epochs, branch identity, interpretation, certificate data, checked bridges, composition and source spans. Independent JSON goals can describe new observations without a registry change.
- Proved agreement across branches of different widths. A [second certificate route](docs/SEMANTICS.md#public-observations) determines the observed value when raw values differ. Checked the original affine claim by a direct Lean equivalence proof. A [contradiction certificate](contracts/gate.ent) accounts for impossible branches while retaining the requirement for a feasible sample overall.
- Shared typed proof reconstruction and dependency checking between both drivers. New `check`, `verify`, `explain` and `audit` commands distinguish a well-typed contract from an accepted proof. Bundle version 1 requires the matching review. Legacy plans still use the separate plan driver.
- Added [conformance, mutation, offline and artifact controls](docs/VALIDATION.md#contract-controls). Matched the 0.0.5 reports under the revised lock and retained [the previous measurements](docs/VALIDATION-005.md).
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

The [review schema](docs/LANGUAGE.md#reviewed-specializations) advances to version 2. Use the original launcher for schema 1. The plan grammar and Core sources are unchanged. All [47 baseline reports](docs/VALIDATION.md#compare-with-001) retained their decisions, diagnostics and dependencies.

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
