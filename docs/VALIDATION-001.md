# Validation for 0.0.1

Historical baseline at `6a4a547`. Use that checkout to repeat the counts. Relative links follow the tree being viewed. Read this page at `6a4a547` via its [original path](https://github.com/yongsk0066/entalith/blob/6a4a5473b8a4c3e6615683f3d96835799b567aa1/docs/VALIDATION.md) for the original files. See [current validation](VALIDATION.md) for the later lock, tests and results.

2026-12-14 · Local milestone · Lean 4.36.0 · Python 3.15.3 · Apple Silicon

The goal was to reconstruct one reviewed decision, show what stops an incomplete proof and transfer a theorem from an existing project. The [roadmap](ROADMAP.md) keeps real execution, user-written contracts and independent installation as separate tests.

## Repeat the checks

Use the [replay setup](REPLAY.md) and run the following from the repository root. The report path is optional. The second command adds three upstream cases using an [explicit checkout](../experiments/README.md#optional-qristal-studies).

```sh
sh tools/check.sh
sh tools/check.sh --individual --qristal "$q" --report "$work/results.json"
```

[The script](../tools/check.sh) builds the isolated library, checks [Core examples and counterexamples](../tests/Core.lean) and runs `leanchecker --fresh` before the [replay suite](../tests/test_replay.py). All tests use reviewed code. The suite batches requests in a fresh directory and deliberately adds a test-only module, including unsound assumptions. Its JSON file is test output. With `--individual`, each example also runs in a fresh process from outside the repository, with unrelated Lean paths and no test-only registrations. The suite compares each full JSON report to the corresponding batch result. All 11 public examples agreed in the full comparison. For a single case, run [one plan](REPLAY.md#repair-the-plan) in isolation.

We also [extracted just the library and tests](CORE.md#build-and-check) into a fresh directory. The build, the restriction example and fresh kernel replay succeeded there. CI defines separate [local and upstream jobs](../.github/workflows/verification.yml) so a failed upstream fetch cannot cancel the local tests.

## Milestone evidence

| Work | Checked result | Boundary |
| --- | --- | --- |
| S01 | [Fixed review](../review/inputs.toml), [challenges](../review/challenges.toml), [reader model](../review/Reader.lean) and [two baselines](../proofs/Baseline.lean) | A reviewer still chooses the definitions, intended theorem and toolchain |
| S02 | [Core](CORE.md), a reconstructed split, alternative repairs, [graph transfer](../proofs/Graph.lean) and [upstream cover](../proofs/Upstream.lean) | Rules have closed signatures. The examples do not certify a production observation or caller |
| S03 | [MIR and Wasm inventories](MEASUREMENTS.md#two-views-of-the-lookup) plus [lookup agreement](../proofs/Layout.lean) | The representation proof starts from hand-written definitions. It leaves the compiler, decoded bytes and field algebra open |

### Same result through different proofs

**Proved.** The successful exposure 17 routes below all conclude `Reader.GlobalBytes`, with the same 35 reachable statement declarations and no logical axioms. In this finite model, both distinct feasible words parse to 00. The reader may still have unresolved internal state.

| Route | Applied rules | Statement | Total declarations | Axioms |
| --- | ---: | ---: | ---: | --- |
| Hand-written Lean | 1 | 35 | 46 | None |
| Direct feasibility and exclusion | 3 | 35 | 110 | None |
| Exclusion reusing the left witness | 5 | 35 | 122 | None |
| Covered split | 7 | 35 | 141 | None |
| Qristal geometry cover | 7 | 35 | 159 | None |
| Paused split, **open** | 5 | 35 | 107 | None |

**Measured.** Each total counts distinct named declarations reached by following the selected goal and applied theorems through types and bodies, including required inductive families. The total includes the statement column. The paused row includes the goal definition and checked prefix, with no join theorem. No row counts imported modules, elapsed time or lines written. The direct Lean proof has the smallest closure. Claims about maintenance effort need the [repair study](RESEARCH.md#authoring-and-repair).

### Other reviewed results

| Goal | Rules | Statement | Total declarations | Axioms |
| --- | ---: | ---: | ---: | --- |
| [Bounds lose precision](../proofs/Limits.lean) | 6 | 40 | 154 | None |
| [Exposure 18 is ambiguous](../proofs/Reader.lean) | 1 | 38 | 94 | None |
| [Sensor threshold](../proofs/Sensor.lean) | 3 | 114 | 211 | None |
| [Lookup agreement](../proofs/Layout.lean) | 4 | 349 | 392 | propext |
| [Cycle optimum and gap](../proofs/Graph.lean) | 3 | 153 | 1,650 | propext, Quot.sound |

The sensor shares the [covered projection rule](../library/Projection.lean) with the reader and has no reader or Qristal dependency. An earlier proof of its interval split with `omega` introduced `Classical.choice`. Replay rejected the theorem under the fixed policy. The accepted proof uses natural-number order lemmas. This checks reuse on a mathematical fixture. The independent crate and user study are still due.

## Failure controls

**Measured.** The full suite matched all 47 expected decisions and diagnostic checks. There were 14 accepted, 16 rejected, 6 open and 11 invalid cases. The 44-case local suite omits graph acceptance, graph substitution and the upstream recovery proof. These totals include whitespace variants and test-only registrations. They provide no estimate of field error rates.

The initial 43 cases at `4488358` retained their decisions, diagnostics, declaration sets and axiom lists. The source lock changed. Four additional cases check ordinary opaque evidence, a law hidden inside an opaque proof, a recursive partial definition and a proof using native evaluation.

| Change | Required observation |
| --- | --- |
| Remove B from the join | Line 8 requests `join.branchB` of type `Reader.Right`. The prefix ends at `Reader.Left` |
| Remove all steps or leave out the conclusion | Open, with no proof of the root |
| Use B from exposure 19, swap positions or reverse inclusion | The required premise and supplied proposition differ |
| Use the original proof for a new graph | The reviewer requests `Graph.ChangedMinimum`. The plan produces `Graph.Minimum`. A separate theorem gives a lowering shift |
| Use bounds alone | The lookup still needs `Layout.Preserves`. A separate counterexample at (1, 1) shows why |
| Retain a law as an axiom | Direct use fails the theorem check. Indirect use reports `Adversarial.hidden → Adversarial.aliasLaw → Adversarial.retainedLaw` |
| Import the same axiom without using it | A clean theorem still passes. The dependency report omits that law |
| Wrap a reviewed proof or a retained law in an opaque declaration | The reviewed proof passes. The retained law appears in the path through `Adversarial.opaqueLaw` |
| Depend on a recursive `partial def` through its logical name | Reject `Adversarial.partialValue` before collecting axioms |
| Prove arithmetic using `native_decide` | Reject the compiler-generated axiom in the dependency path |
| Rename an equivalent proposition | The required nominal identity is missing |
| Inject a command, forge success, introduce a cycle, disconnect a step or exceed plan limits | Invalid, with no approval |

Separate tests change the parser helper, required goal, proof, term limit and axiom allowlist one at a time. Each changed source fails its original digest. No plan can change the registered challenge. [Kernel controls](../tests/Kernel.lean) bypass assembly to submit a real proof of `Reader.Left` at `Reader.GlobalBytes`. The kernel reports a type mismatch. The policy also identifies `sorryAx`. The full run cross-checks transitive axiom sets for 48 named declarations against Lean's `collectAxioms`, including the [deliberately bad rules](../tests/Adversarial.lean).

### A policy change found during review

On Lean 4.36.0 the test function has an opaque logical declaration and a separate compiled declaration marked partial. The previous check saw only the first name and accepted the test proof. The [auditor](../audit/Kernel.lean) now checks the companion flag for opaque declarations. A positive control still accepts an ordinary opaque proof. This is a restriction on admissible dependencies. The earlier observation did not establish an inconsistency in Lean.

The four controls use the same test-only registrations before and after the change. Only the partial case changes decision. No public plan can register these declarations. The tests also compare the [documented diagnostic](REPLAY.md#find-the-missing-premise) with the renderer, replacing the review digest with a placeholder.

**Open.** A successful replay depends on the [review boundary](../SECURITY.md). This suite establishes neither correctness of the launcher and auditor for arbitrary inputs nor independence of the Lean implementation. A successful ambiguity proof is a positive result about two witnesses. A rejected proof by itself gives no counterexample.
