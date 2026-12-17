# Documentation guide

Start by [proving a parity bit](LANGUAGE.md#write-a-contract). Then [repair a missing branch](../README.md#try-a-repair) and [audit a bundle](AUDIT.md#hand-off-a-proof). For the mathematical argument, read [public observations](SEMANTICS.md#public-observations) and [what the bounds determine](SEMANTICS.md#what-the-bounds-determine). To reproduce the results, follow [the validation steps](VALIDATION.md#repeat-the-checks).

The [contribution rules](../CONTRIBUTING.md#how-to-describe-a-result) distinguish four kinds of evidence.

- **Proved** means checked in a pinned Lean kernel with explicit domain, assumptions, permitted axioms and replay instructions.
- **Measured** means observed on a pinned artifact or finite fixture with explicit denominator, controls and exclusions.
- **Proposed** means a design sketch or future interface, accompanied by what would falsify or reopen it.
- **Open** means a missing bridge, execution proof or experiment that still blocks a stronger claim.

## Walkthroughs and reproduction

| Document | Purpose |
| --- | --- |
| [Follow a changed observation](REPAIR.md#keep-the-contract-and-revise-the-facts) | Select the facts, inspect the diff and challenge the explanation of a loss |
| [Rebuild the callers](../experiments/handoff/BUILDERS.md) | Check two Qristal callers and an independently authored Syn contract |
| [Measure maintenance](../experiments/handoff/README.md) | Separate costs of preparation and checking from editing and diagnosis |
| [Check compatibility](COMPATIBILITY.md) | Cross the earlier and development installations and exercise rollback |
| [Audit the release handoffs](../experiments/application/HANDOFF.md) | Check twelve packets and a numeric capture, then challenge a stale result |
| [Install offline](../experiments/distribution/README.md) | Rebuild a verifier from a reviewed archive and compare native product receipts |
| [Compare change costs](../experiments/maintenance/COSTS.md) | Recalculate original timings, then isolate generator and editor work |
| [Independent study](../experiments/maintenance/PILOT.md) | Inspect four AI pairs, all 48 decisions and the effect of interruptions |
| [Study a program change](../experiments/application/README.md) | Reproduce the initial guarantee, repair and counterexample in each application |
| [Carry or refute a guarantee](CHANGE.md) | Recheck a prior theorem, prove its relation to a new model and audit a counterexample |
| [Check an encoder](CODEBOOK.md) | Share a complete table proof across readers with different filters and questions |
| [Prove a project](PROJECTS.md) | Use a lemma twice, diagnose a broken dependency, repair one result and hand it off |
| [Prepare local imports](PREPARATION.md) | Keep approved build products across commands and independently recheck each proof |
| [Review successive edits](SESSION.md) | Check two proof routes, inspect module reuse and independently audit a session packet |
| [Stop a search early](SAMPLING.md) | Prove a byte from actual returns, resume a paused schedule and compare direct exclusion |
| [Verify and audit](AUDIT.md) | Install the pinned toolchain, check a contract, inspect assumptions and replay a data-only bundle |
| [Recover a flag](../experiments/checksum/README.md) | Verify a record with two possible originals and see what changes when one checksum bit is lost |
| [Earlier plan reader](REPLAY.md) | Inspect a registered proof and compare two repairs using the retained `target` grammar |
| [Standalone Core](CORE.md) | Build the standalone Lean 4 library, run `leanchecker --fresh` and test an isolated archive |
| [Check a relative address](ADDRESS.md) | Prove that a vertex can move, strengthen one weight and check when it stays fixed |
| [Forecast project impact](PROJECTS.md#predict-an-edit) | Trace a change to the first broken premise and compare predictions with fresh replay |
| [Compare proof edits](REPAIR.md) | Fill a slot, switch routes or correct an affine certificate while holding the goal fixed |
| [Repair experiment](../experiments/repair/README.md) | Compare manual edits, suggestions and generated evidence on nine matched tasks |
| [Editor setup](EDITOR.md) | Use VS Code or Neovim to find a missing premise, verify a repair and hand it off |
| [Analysis](ANALYSIS.md) | Inspect required types, argument positions, source locations and blocked roots |
| [Current validation](VALIDATION.md) | Repeat the checks and compare statements and dependencies |
| [Validation for 0.8.0](VALIDATION-080.md) | Three recorded applications, codebooks and the initial independent AI trial |
| [Validation for 0.7.0](VALIDATION-070.md) | Cross-file projects, projection sharing and two caller certificates |
| [Validation for 0.6.0](VALIDATION-060.md) | Successive reviews, continuation evidence, scheduling and packet migration |
| [Validation for 0.5.0](VALIDATION-050.md) | Sampled programs, interrupted controllers, precision and packet migration |
| [Validation for 0.4.0](VALIDATION-040.md) | Matched proof repair, generation, stale controls and packet migration |
| [Validation for 0.3.0](VALIDATION-030.md) | Shared analysis, editor clients and delivery checks |
| [Validation for 0.2.0](VALIDATION-020.md) | Execution traces, repeated calls and checkpoint comparisons |
| [Validation for 0.1.0](VALIDATION-010.md) | First authored contracts, independent goals and offline review |
| [Validation for 0.0.5](VALIDATION-005.md) | First tagged source release and replay controls |
| [Validation for 0.0.1](VALIDATION-001.md) | Original baseline and policy controls |
| [Check a ready flag](../experiments/editor/flag/README.md) | Diagnose a partial write after a trap and verify a different order of stores |
| [Change a Rust program](../experiments/status/README.md) | Build a standalone crate and locate a wrong return after changing one line |
| [Assemble a program](../experiments/execution/README.md#assemble-your-own-file) | Supply independent bytes and replay two different effects of a trap |
| [Check a Wasm trace](LANGUAGE.md#write-an-execution-trace) | Try a store followed by a trap on an unregistered file |
| [Wasm invocation](TARGET.md) | Compare the finite and universal claims, the binary grammar and the two-call frame condition |
| [Execution studies](../experiments/execution/README.md) | Recheck edits, measure proof sharing and compare against two engines |
| [Reproducing the studies](../experiments/README.md) | Run the finite Python exhaustive checks and optional Qristal Lean/Wasm probes |
| [Architecture study replay](../experiments/comparison/README.md) | Reproduce the standalone Lean refinement controls and the isolated Why3 and Loom probes |
| [Rust translation replay](../experiments/source/README.md) | Reproduce the shared Rust assertion fixture and the hax, F* and Anneal trials |

## Language and semantics

| Document | Purpose |
| --- | --- |
| [Writing contracts](LANGUAGE.md) | Authored observations, traces and sampling decisions, certificate rules, reviewed imports, limits and the earlier plan grammar |
| [What a claim means](SEMANTICS.md) | Mathematical meaning of `Claim`, `Holds`, `Realized`, `Bridge`, incomplete-search bounds, binary certificates and finite safety |

## Architecture, trust and roadmap

| Document | Purpose |
| --- | --- |
| [Verification architecture](ARCHITECTURE.md) | Current checker boundary, repository layout, three identity connections, change matrix and obligations `M1`–`M9` |
| [Add a project profile](EXTENDING.md) | Follow a question from its semantics to a new driver. Count the shared work across three profiles |
| [What survives a change?](REUSE.md) | Checked prefix and observation transport, verifier sessions, cross-file evidence and host selection criteria |
| [Security and trust](../SECURITY.md) | Untrusted contracts, bundles and executable bytes, axiom allowlist, trusted computing base and vulnerability reporting |
| [Design decisions](DECISIONS.md) | Stable decision IDs, alternatives considered and conditions for reopening each choice |
| [Roadmap to 1.0](ROADMAP.md) | Evidence-ordered milestones from `0.0.1` through `1.0`, exit tests and scope limits |

## Empirical and comparative studies

[Compare clean builds, sessions and batches](../experiments/session/README.md), [change a strict history](../experiments/session/README.md#what-can-cross-a-pause) and [follow two caller traces](../experiments/callers/README.md).

| Document | Purpose |
| --- | --- |
| [Installation and upgrades](../experiments/distribution/README.md) | Rebuild a verifier, reject damaged copies and compare old packets |
| [Three application handoffs](../experiments/application/HANDOFF.md) | Repeat twelve audits and check the links from measurements to contracts |
| [Project study](../experiments/projects/README.md) | Compare predictions with fresh proofs across edits and reviews. Inspect imports, failed lookups and cumulative cost |
| [Sampling comparison](../experiments/sampling/README.md) | Repeat a 225-goal precision comparison, application transfer and two-client checks |
| [Editor checks](../experiments/editor/README.md) | Repeat the repair, program change, delayed response and independent replay tests |
| [Paired edits and a candidate producer](../experiments/authoring/README.md) | Reproduce 20 paired edits, compare generated steps and time local audits |
| [Evidence from the first experiments](MEASUREMENTS.md) | Lean graph bridge, Rust MIR vs. Wasm lookup inventories, memory-mutation control and finite branch counts |
| [What Why3 and Loom change about Entalith](COMPARISON.md) | Measured WP/SP obligation growth in Why3, choice semantics and a shared state and error contract |
| [Rust translation trials](SOURCE.md) | hax to Lean and F*, Anneal capture and the missing table-index invariant |
| [Qristal as a case study](QRISTAL.md) | Nine upstream claims, theorem transfers, net flow, production call path and a pruning counterexample |
| [Research questions and comparisons](RESEARCH.md) | Falsification protocol, backend adoption criteria and the two-domain authoring and repair study |

## Contribution and licensing

See [contributing](../CONTRIBUTING.md) for documentation checks and lock updates, [changes](../CHANGELOG.md) for the release history, and [Apache-2.0](../LICENSE-APACHE) or [MIT](../LICENSE-MIT) for licensing terms.
