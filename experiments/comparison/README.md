# Replaying the architecture studies

These optional studies have separate environments. Run from the repository root. Compare with the [findings and limits](../../docs/COMPARISON.md). Use a disposable directory, trusted dependencies and reviewed checkouts. The tools execute external code. Node's VM context does not isolate hostile JavaScript.

## Local composition

With Lean 4.36.0 installed via elan, run the following. Require exit zero and five declarations with no axiom dependencies.

```sh
lean +leanprover/lean4:v4.36.0 experiments/lean/Refinement.lean
```

For three negative controls change only the indicated application in `fromBranches` in separate temporary copies. Lean 4.36.0 rejected each with an application type mismatch. Verify the reason in each case.

| Original argument | Replacement | Expected missing or mismatched evidence |
| --- | --- | --- |
| `⟨w, a, b⟩` | `⟨w, a⟩` | Both child agreements required |
| `lower W L realize` | `lower W L outer` | A cover from W to U cannot realize L in W |
| `⟨w, a, b⟩` | `⟨w, b, a⟩` | Agreement on B supplied where A was required |

These are Lean type checks on the fixture. The proposed Entalith compiler and its diagnostics remain open.

## Why3

Use Node 26.15.0. The [script](why3.mjs) checks the worker digest before evaluation, sends the small ASCII ParseBuffer messages specified in the [worker protocol](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/trywhy3/worker_proto.ml) and inspects the generated solver input. This decoder handles only the observed response format. A new worker requires a new review. If the live URL has changed, supply a previously verified copy at the published digest.

```sh
work=$(mktemp -d)
curl -fsSL https://why3.org/try/why3_worker.js -o "$work/why3_worker.js"
node experiments/comparison/why3.mjs "$work/why3_worker.js"
```

Expect ten rows with depth, strategy, character count and applications, then two specialization counts of one and zero. Compare all character counts with the table. No external solver is needed.

## Loom

Use Git, Python 3.11 or later and Lean 4.24.0 with its matching Lake. Prepare Mathlib separately, using the revision in Loom's manifest. The cache command downloads compiled dependencies. The [runner](loom.py) reads committed Loom files into a fresh directory and compiles only the imports required by [Choice.lean](Choice.lean). It bypasses the top-level Loom build and needs no external SMT solver.

```sh
work=$(mktemp -d)
git clone https://github.com/verse-lab/loom.git "$work/loom"
git -C "$work/loom" checkout --detach 78928abc9054b31d0bea85985496490baae95244
git clone --depth 1 --branch v4.24.0 https://github.com/leanprover-community/mathlib4.git "$work/mathlib"
(
  set -e
  cd "$work/mathlib"
  lake exe cache get Mathlib/Order/CompleteLattice/Basic.lean \
    Mathlib/Order/CompleteBooleanAlgebra.lean Mathlib/Logic/Function/Basic.lean \
    Mathlib/Data/W/Basic.lean Mathlib/Data/FinEnum.lean
  lake build Plausible.Gen
)
python3 experiments/comparison/loom.py "$work/loom" "$work/mathlib"
```

Expect 17 modules, four checked declarations with exactly the three dependencies in the report and no proof errors. The upstream unused-variable warning is expected. These scripts are for inspecting research outputs. They do not authorize evidence for a release.
