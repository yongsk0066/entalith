# Design decisions

These decisions guide experiments. They do not describe shipped features. Keep identifiers stable. A replacement records the old ID, new evidence, rejected alternative and reason for reopening.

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
