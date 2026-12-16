# What Why3 and Loom change about Entalith

2026-12-14 · Source review and isolated experiments · [Run the studies](../experiments/comparison/README.md)

Suppose two decoders have the same type. A proof about the first one assumes that parsing preserves the requested output. Substituting the second requires that law for the second parser. Even after proving it, a run that found one successful branch cannot establish agreement across all branches. Why3 supplies a useful model of *what work remains after substitution*. Loom makes precise *which interpretation of an execution generated that work*.

## Why3

We read [Why3 at 7dcb42a](https://gitlab.inria.fr/why3/why3/-/tree/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad). We ran the [Try Why3 worker](https://why3.org/try/why3_worker.js) separately. The worker is identified by digest below. Its correspondence to that source revision is unknown.

1. **Generate.** WhyML contracts produce verification conditions (VCs). The [calculus](https://why3.org/doc/vcgen.html) propagates a postcondition backwards through the body. Local strongest postconditions describe intermediate states at a join. The [implementation](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/mlw/vc.ml) selects strategies and simplifies formulas. A join can remove repeated continuations. In Entalith, hash sharing alone will miss copies under different substitutions. Require a relation to the joined state, then prove the common continuation once.
2. **Instantiate.** Under [module cloning](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/doc/syntaxref.rst#L1653), abstract laws become proof goals by default. Derived lemmas survive substitution. For a new parser or representation, Entalith should reopen its laws, retain generic theorems and record any intentionally retained assumptions in the public conclusion.
3. **Transform.** A [task](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/core/task.mli#L37) carries declaration history. [Transformations](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/core/trans.mli#L22) can yield lists of new tasks. A [driver](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/driver/driver.mli#L70) prepares and submits them. Our strict path needs a checked implication from the transformed obligations back to the original, including the zero-child case. [A Formalization of Core Why3 in Coq](https://www.sandia.gov/app/uploads/sites/222/2024/02/cohen_popl24_why3.pdf) gives a useful precedent for proving transformations of a specified logic fragment.
4. **Maintain.** [Session merging](https://gitlab.inria.fr/why3/why3/-/blob/7dcb42aa35b474b1b6c2d72df5fd52599c5f15ad/src/session/session_itp.ml#L1606) associates subgoals, propagates obsolescence and retains detached attempts. A near match is valuable for retrieving a prior script. Entalith should let even a successful match suggest a candidate only. An independent audit still has to check its current conclusion.

### Measured generation cost

We varied the number of sequential conditionals in one integer function. Each step adds or subtracts its index. The final predicate is uninterpreted. Each row compares two annotations of the same body. We counted predicate applications and ASCII characters from the start of the SMT prelude through the check command, including whitespace, in the one generated task per run.

| Branch points | WP applications | SP applications | WP characters | SP characters |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2 | 1 | 453 | 411 |
| 2 | 4 | 1 | 784 | 517 |
| 4 | 16 | 1 | 3,346 | 807 |
| 8 | 256 | 1 | 119,606 | 1,627 |
| 10 | 1,024 | 1 | 577,353 | 2,217 |

**Control.** Specializing the law `f(x) = x` to integer successor generated one false goal. Explicitly retaining the axiom generated zero tasks. Successor at zero refutes the law. This is the documented effect of trusting an axiom. Counting remaining tasks alone cannot tell whether a user discharged or assumed it.

The [probe](../experiments/comparison/why3.mjs) used Node 26.15.0 on Apple Silicon and worker SHA-256 `b7644de7d8e3ee5657a27e650065eb4e5332848efb5773c5fa4c74488b2c4902`. All 12 inputs produced the expected counts. We measured printed input to a solver. This branch series measured generation only. The separate bounded study below also runs a solver. Neither study compares proof times or exercises desktop session migration. A compact but imprecise join can leave a harder proof. Require comparable results and measure total check time before choosing a default.

The [Entalith follow-up](../experiments/execution/README.md#branch-joins) uses the same depths and integer updates with explicit memory and epoch. Its two proofs establish the same conditional goal in Lean. Replaying the general theorem costs more on the smallest inputs. At depth ten, the joined route uses the final hypothesis once and the direct route uses it 1,024 times. These counts describe Lean proof terms. The table above counts predicates in Why3 output.

## Loom

The [POPL paper](https://ilyasergey.net/assets/pdf/papers/loom-popl26.pdf) derives verification from executable monadic semantics. Our implementation observations refer to [the public snapshot 78928ab](https://github.com/verse-lab/loom/tree/78928abc9054b31d0bea85985496490baae95244).

- An [ordered monad algebra](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/MonadAlgebras/Defs.lean#L80) interprets computations of assertions and supplies laws for pure values and sequencing. Mapping a postcondition over a computation and interpreting the result yields a [predicate transformer](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/MonadAlgebras/WP/Basic.lean#L19). Sequencing justifies feeding the continuation's precondition to the first computation.
- The [exception instance](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/MonadAlgebras/Instances/ExceptT.lean#L17) takes a predicate on errors. A change to the handler can change the claim while leaving the body untouched. [Nondeterministic choice](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/MonadAlgebras/NonDetT/Basic.lean#L517) similarly depends on the selected interpretation. Total demonic constrained choice requires a possible choice and agreement on every permitted choice. The loop rule also requires decrease.
- Proof routes have different dependencies. In this snapshot the [SMT tactic](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/SMT.lean#L212) uses a solver trust axiom on its unsatisfiable path. An [asynchronous path](https://github.com/verse-lab/loom/blob/78928abc9054b31d0bea85985496490baae95244/Loom/TacticAsync.lean#L78) admits a goal after a positive result. Neither path was used in our proofs. Inspect each theorem's actual dependencies. Applying a single trust label to all of Loom would lose this distinction.

### Checked interpretation changes

**Proved in the upstream setting.** We compiled 17 modules from the pinned Loom source under Lean 4.24.0 and Mathlib at `f897ebc`. The [four statements](../experiments/comparison/Choice.lean) use Loom's own WP lemmas over `NonDetT Id`, the same postcondition that the output equals false and two choice domains.

| Domain | Interpretation | Theorem checked | Reason |
| --- | --- | --- | --- |
| Both Booleans | Total angelic | WP holds | false is available |
| Both Booleans | Total demonic | WP fails | true is available too |
| No allowed Boolean | Partial demonic | WP holds | No permitted choice violates the condition |
| No allowed Boolean | Total demonic | WP fails | No choice exists |

All four reported propext, Classical.choice and Quot.sound. They exceed the constructive allowlist in the [current replayer](REPLAY.md). This run checks a mathematical interpretation in a separate environment. It establishes no import into Lean 4.36, runtime behavior or identity between nondeterministic programs and physical explanations. A feasible QR world and a terminating machine execution require different witnesses.

## One bounded computation

The [reference](../review/Bounded.lean) takes a state in 0 through 3 and a direction. Add one for up or subtract one for down, using mathematical integers. Success returns the proposed value and sets the state to that value. Crossing a boundary exposes only the attempted value, −1 or 4. The specification quantifies over all eight inputs. There is no scheduling choice, divergence or post-error state in this observation. A second specification forbids all errors without changing the computation. At 0, down must fail. At 3, up must fail.

This control tests agreement on a small observation. The WhyML program was translated by hand and the Loom proof reuses the direct Lean result. The [admission decision](RESEARCH.md#backend-adoption) concerns these artifacts and their dependencies. A comparison of authoring cost needs [a separate experiment](RESEARCH.md#matched-effort).

### Composed and direct proofs

[Direct Lean](../proofs/Bounded.lean) splits on the four states and both directions. It proves the valid contract and refutes the no-error contract. The [composed plan](../examples/bounded.ent) has two independently proved direction facts and one `Core.Rule` that combines them by Boolean elimination. Both it and the [one-step baseline](../examples/bounded_direct.ent) reach exactly `Bounded.Valid` under Lean 4.36.0, using only `propext`. Their selected closures have 159 statement dependencies each and 368 and 375 declarations in total, respectively. Each excludes the other proof. Asking either for `Bounded.NoError` fails at the root. Removing the down fact leaves an open premise. Only the separate counterexample establishes falsity.

There is one custom combining rule, two branch proofs and one wrapper theorem in addition to the common specification and four-state eliminator. The direct route needs no custom rule. This is a small control for changes in interpretation. We have no evidence of a recurring authoring advantage here.

### WhyML translation

The [hand translation](../experiments/comparison/Bounded.mlw) uses a fresh integer reference initialized to the input state, a temporary for the branch result and an exception carrying that result. The error postcondition ignores the reference. The [runner](../experiments/comparison/why3.mjs) varies the annotation and replaces just the exception condition for the negative control. It checks one task per variant, counts copies of the final state equality, and passes the emitted text to Z3 4.15.4. The solver checks the **negation** of each VC.

| Strategy | Error policy | SMT characters | Final state equalities | Solver |
| --- | --- | ---: | ---: | --- |
| WP | Permit boundary errors | 1,611 | 2 | unsat |
| WP | Forbid errors | 1,401 | 2 | sat |
| SP | Permit boundary errors | 977 | 1 | unsat |
| SP | Forbid errors | 876 | 1 | sat |

The compact version shares the continuation after the update. We inspected the emitted bounds, exceptional branch and postconditions. The correspondence of this translation with the reference, generation and solver results remain outside replay. No proof term or reconstruction from the solver returned to the root.

### Loom local rule

The [Lean comparison](../experiments/comparison/BoundedLoom.lean) imports the same reference and direct proof, recompiled in the isolated Loom environment. Its `StateT Int (ExceptT Int Id)` program agrees with the reference on every input by `operational`, with no axioms. The `adequate` theorem derives the observation rule for any computation in this stack, state, success predicate and handler from Loom's state and exception WP laws. The local rule specializes that result, then transports the direct proof and its counterexample. This checks the interpretation and its use. It does not measure independent proof automation.

The adequacy, local rule, positive and negative theorems all report `propext`, `Classical.choice` and `Quot.sound`. The local rule therefore stays outside strict replay. Keep state updates and error interpretation explicit in future execution rules. A backend needs both a correspondence proof and admissible dependencies.

## Recurring work against direct Lean

[The independent trial](../experiments/application/EFFORT.md) used the same library from an ordinary contract and from a theorem submitted as Lean. The reviewer supplied the required type. Both passed four positive questions and produced two disagreements. The two changes in each domain took longer at the median through Entalith. The [assumption comparison](../experiments/application/README.md#compare-the-two-routes) includes policy and dependencies. The workflows differ in who compiles the proof source and when the issuer audits a packet.

A recipient can inspect and audit an Entalith packet as data without importing a submitter's definitions. This is a useful distinction for handoff. The study did not price the risk of compiling unknown Lean sources. It used reviewed examples. No participant in this trial used Why3 or Loom. Their earlier comparisons answer different questions.

## Architecture choice

| Alternative | What it would buy | What remains for Entalith | When to reconsider |
| --- | --- | --- | --- |
| Generate WhyML for the whole language | Existing VC generation, transformations and sessions | Meaning of machine and observation models, translation and proof reconstruction | A bounded fragment round-trips under the same challenge and reduces total authoring cost |
| Encode every target as a Loom interpreter | Compositional WP rules and executable models | Adequacy for the actual artifacts, theorem dependencies and cross-version replay | One effectful kernel works under the release policy with lower maintenance cost |
| Use a Lean library directly | Fewest moving parts and explicit lemmas | User-facing scope checks, change diagnostics and portable replay | Keep this as the mandatory control at every release |
| **Selected for evaluation** | A small typed composition language with local execution calculi | Prove reconstruction, demonstrate user benefit and maintain the limited frontend | Stop expanding syntax if direct Lean wins under equal claims |

Use Why3 as a VC and session reference and Loom as an execution-semantics reference. Both are candidates for optional adapters. A Lean 4.36 proof cannot depend on a log produced by the 4.24 study. See the [architecture](ARCHITECTURE.md) for the handoff and [comparison protocol](RESEARCH.md) for the experiments still needed.
