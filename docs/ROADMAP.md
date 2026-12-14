# Roadmap

**Current status: research before 0.0.1.** Milestones are acceptance criteria. No version has been released. The [measurements](MEASUREMENTS.md) support a mathematical bridge and identify a small compiled target. We have no proof about the execution of that binary.

## Release conditions

| Milestone | Evidence required to advance |
| --- | --- |
| 0.0.1 | A separate Lean/Std Core, implication and transfer rules, scope checks, a real upstream import, a measured artifact or extraction and documented backend limits |
| 0.0.5 | A checked contract for a real target, all three binary witnesses, typed imports, a finite safety certificate and a documented backend comparison |
| 0.1 | An independent language alpha with a user-authored example, a composed claim, replay of the real target, source diagnostics and audit |
| 0.2 | A reusable Wasm subset with decoding, instantiation, ABI, prestate and evaluation soundness for an actual module |
| 0.5 | A quantitative example, a concrete scheduler transition and a finite multi-branch recovery proof |
| 1.0 | Stable syntax, semantics and policy, at least two real applications within Qristal, an independent external crate and reproducible evidence bundles |

An early target may be a wrapper if the claim names only that wrapper. A verified source refinement may replace the early Wasm route with a recorded decision. Wasm is still required at 0.2. External success logs, a manually recreated function or finite execution tests alone cannot satisfy either proof requirement.

## Initial work

| ID | Evidence so far | Next acceptance check |
| --- | --- | --- |
| A01 | Standalone repository and pinned experiments | Review licensing before publication and build the isolated Core package |
| A02 | [Default upstream checks](MEASUREMENTS.md#upstream-checks) reproduced | Refresh on each revision change |
| A03 | [Nine claims](QRISTAL.md#claims-and-missing-evidence) with separate gaps | Encode the subject identities and dependencies |
| A04 | Lean predicates, Holds and an explicit transfer rule | Move general rules to an independent package |
| A05 | Transfer and a refuted scope widening | Prove implication composition and general scope restrictions |
| A06 | Imported original graph and recovery theorems, checked axiom dependencies | Independently compare the intended statements and their definitions |
| A07 | Graph call path and net-flow lemma recorded | Relate the actual accumulator and budgeted calls to those definitions |
| A08 | Two Wasm modules measured with controls | Compare source tools under pinned conditions and justify the decoder |
| A09 | Scope, balance, emptiness, axiom, polynomial and memory controls explored | Add cross-target, forged status, stale epoch and frontend rejection cases |
| A10 | Local reproduction and checks for the public tree | Run full proof replay in a controlled environment and record review |

## Ordered work

The S numbers identify tasks. Independent experiments may proceed together. Each milestone retains its own acceptance criteria.

### Core and first target

- **S01** Freeze inputs, policy, dependency versions and the claim inventory.
- **S02** Build Core with [M1, M2 and the initial M4 rules](ARCHITECTURE.md#proof-obligations). Disallow the conversion of metadata to proof.
- **S03** Compare translation and disassembly on field multiplication and graph acceptance. Measure unsupported features and remaining trust.
- **S04** Prove the [product contract](ARCHITECTURE.md#first-artifact-contract) or a justified smaller real target. Reject a changed table and an unsatisfied prestate.
- **S05** Prove the binary witness rules and link the graph premises. Test inconsistent and ambiguous cases.
- **S06** Bind imported declarations and dependencies to a reviewed challenge. Reject a substituted definition.
- **S07** Compare hax Lean, hax F* and Anneal for one fixed contract. Record exact blockers. Backend adoption is optional.
- **S08** Replay a finite state invariant with initial containment and successor closure. Prohibit widening to more jobs or inferring liveness.

### Independent language

- **S09** Try restricted Lean syntax early. Test source spans, name resolution, malformed literals and rejected raw commands.
- **S10** Elaborate contracts, witnesses, bridges and composition to explicit proof obligations. Check the example with a missing branch.
- **S11** Deliver `check`, `verify`, `explain` and `audit` with stable diagnostics, policy and lock inputs.
- **S12** Reproduce a real proof and a basic independent example without editing Lean. Exercise positive and negative fixtures. Initial coverage targets are 20 conformance cases and 10 semantic mutations. Report uncovered behaviors.

### Artifact and application

- **S13** Define the supported Wasm instructions, sections, validation and initial state.
- **S14** Prove evaluation or verification condition soundness. Report fuel exhaustion as unknown.
- **S15** Apply the engine to a real compiled kernel. Add a second contract if S04 already proved the product.
- **S16** Replay independently, including changes to bytes, ABI and build identity.
- **S17** Prove an error composition rule with explicit units, domain and rounding assumptions.
- **S18** Apply it to a bounded sampler or projection. Identify any remaining gap to floating-point code.
- **S19** Prove one actual transition preserves ownership, charging and epoch invariants.
- **S20** Combine coverage, feasible witnesses and projections across a finite interrupted search. Test early with the two-cell protocol. Require a justification for every discarded region.

### Stable scope

- **S21** Audit changes to statements, definitions, targets, dependencies and cache keys.
- **S22** Apply the same rules to a separate crate. A possible case is a sensor system with several fault explanations but one observable status bit.
- **S23** Run the [comparative study](RESEARCH.md), record negative results, audit installation and publish a support matrix.
- **S24** Freeze the supported language and replay format. Document exclusions and unresolved research questions.

Native instructions, general LLVM refinement, full IEEE arithmetic, distributed liveness and editor integrations remain future work. They do not block a narrow first release.
