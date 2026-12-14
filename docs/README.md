# Documentation guide

Start with [an interrupted proof](REPLAY.md). You can repair it by editing a single plan. For the mathematical argument, read [what the bounds determine](SEMANTICS.md#what-the-bounds-determine). To check the evidence independently, follow [the validation steps](VALIDATION.md#repeat-the-checks).

The [contribution rules](../CONTRIBUTING.md#how-to-describe-a-result) distinguish four kinds of evidence.

- **Proved** means checked in a pinned Lean kernel with explicit domain, assumptions, permitted axioms and replay instructions.
- **Measured** means observed on a pinned artifact or finite fixture with explicit denominator, controls and exclusions.
- **Proposed** means a design sketch or future interface, accompanied by what would falsify or reopen it.
- **Open** means a missing bridge, execution proof or experiment that still blocks a stronger claim.

## Walkthroughs and reproduction

| Document | Purpose |
| --- | --- |
| [Replay a decision](REPLAY.md) | Run the `0.0.1` plan launcher, inspect an open premise on an interrupted proof and compare two repairs |
| [Core 0.0.1](CORE.md) | Build the standalone Lean 4 library, run `leanchecker --fresh` and test an isolated archive |
| [Validation for 0.0.1](VALIDATION.md) | Repeat the positive and negative controls, compare dependencies and check each plan in a separate process |
| [Reproducing the studies](../experiments/README.md) | Run the finite Python exhaustive checks and optional Qristal Lean/Wasm probes |
| [Architecture study replay](../experiments/comparison/README.md) | Reproduce the standalone Lean refinement controls and the isolated Why3 and Loom probes |

## Language and semantics

| Document | Purpose |
| --- | --- |
| [Language and compiler design](LANGUAGE.md) | `0.0.1` data-only `.ent` plan grammar and limits, followed by `Proposed` `0.1` contract sketches |
| [What a claim means](SEMANTICS.md) | Mathematical meaning of `Claim`, `Holds`, `Realized`, `Bridge`, incomplete-search bounds and binary certificates |

## Architecture, trust and roadmap

| Document | Purpose |
| --- | --- |
| [Verification architecture](ARCHITECTURE.md) | Implemented `0.0.1` boundary, repository codemap, three identity connections, change matrix and obligations `M1`–`M9` |
| [Security and trust](../SECURITY.md) | Untrusted `.ent` boundary, axiom allowlist, trusted computing base and vulnerability reporting |
| [Design decisions](DECISIONS.md) | Numbered decisions `ADR-001`–`ADR-031`, rejected shortcuts and conditions for reopening each choice |
| [Roadmap to 1.0](ROADMAP.md) | Evidence-ordered milestones from `0.0.1` through `1.0`, exit tests and scope limits |

## Empirical and comparative studies

| Document | Purpose |
| --- | --- |
| [Evidence from the first experiments](MEASUREMENTS.md) | Lean graph bridge, Rust MIR vs. Wasm lookup inventories, memory-mutation control and finite branch counts |
| [What Why3 and Loom change about Entalith](COMPARISON.md) | Measured WP/SP obligation growth in Why3, choice-semantics reversals in Loom and architecture trade-offs |
| [Qristal as a case study](QRISTAL.md) | Nine upstream claims, two `0.0.1` theorem transfers, production call path and a pruning counterexample |
| [Research questions and comparisons](RESEARCH.md) | Falsification protocol, backend adoption criteria and the two-domain authoring and repair study |

## Contribution and licensing

See [contributing](../CONTRIBUTING.md) for documentation checks and lock updates, [changes](../CHANGELOG.md) for the unreleased history, and [Apache-2.0](../LICENSE-APACHE) or [MIT](../LICENSE-MIT) for licensing terms.
