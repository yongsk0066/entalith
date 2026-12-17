# What a claim means

The [Lean Core](CORE.md) implements claims, explicit assumptions, scope, transfer and reconstruction. The [projection library](../library/Projection.lean) specializes them to decisions about feasible worlds. The binary and publication sections below give applications with explicit limits. The [sampling example](#numerical-and-temporal-extensions) composes a numerical bound, scheduling invariant and proof about actual returns.

## An example with two branches

Suppose a reader sees a damaged symbol. Two different alignments explain the pixels. Under alignment A the equations force the payload `00`. Under B they force `11`. A proof of uniqueness for each alignment is compatible with ambiguity for the image. If A finishes and B times out, the useful answer is a candidate `00` with an unresolved obligation for B.

Calling an answer unique requires fixing the output first. A codeword, parsed bytes, a displayed string and physical coordinates induce different equivalence relations. Two codewords can agree on bytes. Identical text can conceal different bytes.

## Statements and evidence

A statement consists of a typed subject X and predicates D, A and G on X. D describes the input and execution domain. A lists assumptions. G states the guarantee.

$$
\mathrm{Holds}(D,A,G) := \forall x:X,\ D(x) \Rightarrow A(x) \Rightarrow G(x).
$$

The subject may be a mathematical value, source execution, machine trace or a particular call. Where the conclusion depends on a graph, byte sequence, epoch or parser, include that parameter in the statement. Make it impossible to relabel a proof about graph g as one about graph g′ without an explicit equality or transport proof.

Record the proof, identity of referenced definitions, scope, provenance and trusted components separately. A manifest can identify a statement but carries no logical force. Keep at least these questions independent.

| Question | Examples |
| --- | --- |
| What happened during checking? | Checked, disproved, open, timed out, unsupported, stale |
| What supports the conclusion? | Kernel proof, proved checker with checked input, external tool, assumption |
| Where does it hold? | A whole declared domain, finite model, bounded prefix, single instance |
| What was checked? | Definition, source model, specific bytes, execution result |
| Is it admissible? | Project policy accepts, rejects or needs review |

A kernel proof over a three-job abstraction remains a statement about three jobs. An external tool may handle a larger domain with additional assumptions. Neither fact orders the two results by a single score.

## Transfer and refinement

For concrete claim C, abstract claim S and relation R, require both obligations below, together with a proof of S.

$$
\begin{aligned}
D_C(x) \land A_C(x) &\Rightarrow
 \exists y,\ D_S(y) \land A_S(y) \land R(x,y),\\
R(x,y) \land G_S(y) &\Rightarrow G_C(x).
\end{aligned}
$$

Every relevant concrete execution needs a related abstract execution. Choosing a single successful path cannot rule out another path that traps. Termination needs progress as well as coverage. Liveness additionally needs a justification for stuttering, divergence and fairness. A bounded evaluator that runs out of fuel has established neither success nor divergence.

To replace a contract while preserving callers, show that the old precondition implies the new one and that the new guarantee implies the old one under the old precondition. Compare termination, exceptions, memory effects, cost and environment assumptions as well. Test that valid calls exist. A checker which rejects every input can satisfy a one-way soundness implication.

## Inference with incomplete search

Fix observations y, a model M and the feasible worlds W consistent with both. Maintain evidence for the inclusions

$$
L \subseteq W_M(y) \subseteq U.
$$

L contains certified feasible examples. U covers everything still possible, including work deferred by a budget. Let P project a world onto the chosen output. The following rules are sufficient and deliberately incomplete.

| Decision | Required evidence |
| --- | --- |
| Unique p | Some world in L and every world in U projects to p |
| Ambiguous | Two worlds in L with different projections |
| Inconsistent | U is empty or a direct proof excludes all of W |
| Unknown | None of the preceding obligations has been met |

An alternative proof of uniqueness supplies one feasible witness for p and rules out the existence of any feasible world with output different from p. This can succeed with a loose U. It gives a strong direct baseline against which to compare a certificate built from individual branches.

If parsing can fail, choose whether failure belongs to the output or whether validity is an explicit premise of the model. An empty set of valid explanations cannot establish that the scene has no symbol unless the model justifies that inference. A claim about the physical original additionally assumes the real world belongs to W.

At a split, cover the parent by its children. When dropping a region, exclude all feasible worlds in that region. When pausing, keep its unresolved contribution in U. A new exposure needs a relation between tracks and a new observation model. Carry shared latent variables across frames. Only eliminate variables shown to be local to one exposure.

### What the bounds determine

**Proved.** Suppose L is a subset of U and the only information about W is that it lies between them. A decision is forced when it holds for **every** such W. The [interval theorems](../library/Intervals.lean) give three equivalences.

| Forced conclusion | Necessary and sufficient condition | Endpoint giving necessity |
| --- | --- | --- |
| The unique output is p | L has a witness and all of U projects to p | W = L for existence, W = U for agreement |
| Two outputs differ | Two members of L have different outputs | W = L |
| No explanation exists | U is empty | W = U |

These equivalences require both endpoints to be possible. Additional constraints on W can exclude an endpoint. [A checked example](../proofs/Limits.lean) keeps the exact feasible set at exposure 17 but enlarges the upper set to every word at that exposure. One added word projects to 11. A decision from those bounds alone is impossible even though the exact model proves 00. This is why a direct proof can recover information lost in a summary.

## Two derivations of the same result

**Proved in a small model.** The [Core rule](../Entalith/Core/Rule.lean) generalizes the [original Lean study](../experiments/lean/Refinement.lean). Fix a goal G. Each rule exposes a proposition N and a function from N to G. Replacing N by a new obligation K requires a function from K to N. For two goals, combining their rules retains both premises. These are sufficient conditions. Rejection of one derivation leaves other derivations available.

For an output p the common goal requires a feasible world and agreement over W. The branch derivation accepts one witness in L, a realization into W, a cover from W into U, a split covering U by A and B, and agreement on each child. The direct derivation accepts a feasible world and excludes any differing output given decidable output equality. The first may fail when U includes a spurious rival. This does not invalidate the second. Overlaps and empty children are legal. Requiring existence independently in each child would reject valid covers.

Lean 4.36.0 reported no axiom dependencies for replay, fromBranches, exclude, missingBranch and vacuous. The last two refute closing the goal from a single inspected branch or an empty domain. [Replay instructions](../experiments/comparison/README.md) are independent of Qristal. The [reader library](../proofs/Reader.lean) and [baselines](../proofs/Baseline.lean) prove the same independently declared goal. [Plan replay](REPLAY.md) checks both routes. [Contract verification and offline audit](AUDIT.md) now check a submitted derivation. Constructing a cover from operational search, incremental reuse and cross-host qualification remain open.

## Binary certificates

For one branch over GF(2), write the observation as $Ax=b$ and output as $Fx \oplus c$. Here c can represent the reference word before a correction. All witnesses include the same branch identity, column order and dimensions.

| Claim | Witness and checks | Reason |
| --- | --- | --- |
| A unique output p | $Ax_0=b$, $F=MA$, $p=Mb\oplus c$ | Every solution gives p and one exists |
| Two possible outputs | $Ax_0=b$, $Ah=0$, $Fh\ne0$ | $x_0$ and $x_0\oplus h$ differ after projection |
| No solution | $u^TA=0$, $u^Tb=1$ | A solution would imply $0=1$ |

These implications concern the stated equations. If the equations only overapproximate a physical branch, their solutions are insufficient as feasible-world witnesses. A separate realization argument must lift each proposed lower witness back to W. Upper bounds need the opposite inclusion. This asymmetry also applies when an optimizer discards an expensive alternative. See the [two-vertex example](QRISTAL.md#a-counterexample-to-pruning).

### Executable binary checks

**Proved in Lean 4.36.0** under the strict policy allowing `propext` and `Quot.sound`. The [linear algebra](../library/binary/Linear.lean) proves that row combinations commute with applying the matrix, and that multiplying an XOR gives the XOR of the two products. The [three soundness theorems](../library/binary/Certificates.lean) work for arbitrary finite dimensions. Input and witness types fix the dimensions they share. Acceptance also implies equality of the branch and each ordered column identifier. A system must supply distinct identifiers. The [public applications](../review/Affine.lean) additionally fix the expected branch and column names independently of both inputs. Each conclusion retains `Identified`. The branch must match, and the identifier at position i in the system can equal the reviewed identifier at j exactly when i equals j. The [controls](../tests/Binary.lean) relabel both the witness and system together. This preserves the matrix check and fails the reviewed check. Connecting this mathematical index to a caller's bytes remains open.

The [three-column example](../review/Affine.lean) fixes $x_0 \oplus x_1=1$ and $x_1 \oplus x_2=0$. Both 100 and 011 satisfy the observations, written in column order. The [first witness](../proofs/Affine.lean) combines the two rows and repeats the second, then flips the first output bit. Both assignments give 00. Exposing the first and third columns with the same offset gives 00 and 11. Duplicating the first observation with a different right-hand side instead yields a contradiction.

```sh
python3 tools/replay.py unique examples/unique.ent
python3 tools/replay.py ambiguous examples/ambiguous.ent
python3 tools/replay.py inconsistent examples/inconsistent.ent
```

A [control](../tests/Binary.lean) restricts the physical set to 100. Every physical assignment then satisfies the relaxed equations, even though two physical outputs are impossible. The numbers 17–19 identify toy branches. They carry no implicit transfer to camera exposures. The [independent oracle](../tests/affine_oracle.py) checks each candidate in the smaller [finite study](MEASUREMENTS.md) by enumerating assignments. General soundness leaves completeness and efficient witness generation open.

### Repair an equation combination

[Repair of a factor](../experiments/handoff/Factor.lean) works on augmented rows. Both coefficients and the right side must agree. A correction for the residual can be added to a partial solution. To preserve a particular combination, only earlier rows selected by its nonzero coefficients need individual reconstructions. A checked substitution with equation map `C` lets an earlier factor `M` produce `M C`. Check the current witness, current indices and both observation offsets. A valid current certificate on its own says nothing about the substitution used to find it.

[Packed checks](../experiments/handoff/Packed.lean) place coefficient `i` in bit `i` and the affine value in bit `n` for `n` inputs. The development proofs relate bounded codes, printed order, products, parity, witnesses, factors, directions and contradictions to the ordinary checks. External dimensions and high bits still require validation. [Kernel timings](../experiments/handoff/RESULTS.md#pack-a-row) include the extra declarations needed by the packed route.

## Public observations

In [the parity example](../contracts/parity.ent), `10` and `01` are both feasible. The projected word cannot be constant. Every feasible word still has parity one. The [direct proofs](../proofs/Observation.lean) establish both the failure of raw uniqueness for every proposed word and the public contract. They also prove that the western raw claim in [recovery](../contracts/recovery.ent) is equivalent to the original `Affine.Fixed`.

Each [branch](../library/binary/Observation.lean) has an epoch, a numeric identity, a fixed column order and a system over GF(2). The equation is $Ax=b$, the projection is $p(x)=Fx+c$ and the view is $v(y)=Gy+d$. A sample chooses an actual branch in the specified list and an assignment of that branch's input width. Its public observation is $v(p(x))$. All public outputs have the specified width.

For the **contract**, at least one sample must be permitted and every permitted sample must give the requested answer. Membership in the branch list, equality of epoch and satisfaction of the equations determine permission. The goal depends on the equations and both maps. It is independent of witnesses, proof strategy and the names chosen in the source.

There are two sufficient ways to establish `Aligned` for one branch.

1. Prove `Raw` using a feasible witness and a matrix $M$ with $MA=F$ and $Mb+c=p$. The [transport theorem](../library/binary/Observation.lean) applies `bridge_sound` with the identity relation on assignments, then checks $v(p)$ against the public answer. This route exposes an independently useful intermediate fact.
2. [Compose the maps first](../library/binary/View.lean). The proved output identity is $G(Fx+c)+d=(GF)x+(Gc+d)$. Apply the same factor checker to $GF$ and $Gc+d$. The witness is still mandatory. This route can succeed when several projected words share one public observation.

A branch with inconsistent equations can supply a different kind of evidence. The [contradiction rule](../library/binary/Certificates.lean) checks that a combination of rows yields $0=1$. Its conclusion `Vacant` fixes the branch, epoch and width and excludes a feasible input. Such a proof yields no observed value.

`agree` folds over the exact list. A `Covered` proof contains an `Aligned` or `Vacant` proof at each position. Its Boolean index is proved equivalent to the existence of a permitted sample in that list. The empty list starts at false. Prepending an aligned branch sets the index to true. Prepending a vacant one preserves the tail index. Only a true index can establish the contract. [Direct proofs](../proofs/Observation.lean) accept a live branch before or after an impossible one and refute every proposed answer on an empty union. See the [enumerated cases](VALIDATION.md#precision-of-the-proof-route).

This contract quantifies over mathematical assignments. A proof that a hardware reading, a parser implementation or a search covers the declared alternatives remains a separate obligation. Changing an epoch or a view changes the requested type, even when the active observations happen to agree.

## When a guarantee survives

For a permitted input predicate `P`, a public reading `f` and a selected value `a`, `Unique P f a` requires a witness and agreement. They can have different lifetimes. Restricting `P` preserves agreement and can destroy the only witness. Adding inputs can keep that witness and destroy agreement.

[The change lemmas](../library/Change.lean) reuse the ordinary bridge, narrowing and split laws. Write `R x y` for a relation from a current input `x` to a previous one `y`. If each current input has a permitted predecessor and agreement on that predecessor gives the desired reading, agreement transfers. Supply current existence separately.

| Relationship | Sufficient argument |
| --- | --- |
| Same permitted inputs | Transfer agreement in both directions if the readings correspond both ways. Reuse a witness only at the required predicate |
| Fewer inputs | Use inclusion and exhibit a retained input |
| More inputs or partial overlap | Cover the current inputs by a retained part and extra cases. Transfer just the retained part. Prove agreement on all extra cases. The cover may overlap |
| New representation | Give a map on readings, prove that it sends the selected answer to the new one, and show it commutes with observation on related inputs |
| Previously empty | Show that each current solution would supply a previous one |
| Previously ambiguous | Realize the conflicting old inputs in the new model and show their readings still differ. A map that collapses two answers can erase the conflict |

[Row transport](../library/binary/Change.lean) applies the same permutation of **indices** to combination coefficients, row columns and right sides. Permutation invariance of parity gives the same products. Identical rows can occupy different positions. A partial correspondence can suffice if every used combination still gives the required coefficients and constant. Check that condition, the entire public map and a current witness. No equality of feasible sets follows from a single preserved factor.

[The executable specialization](../library/binary/Recode.lean) checks an affine substitution between single-branch models and the same output across both. [A checked objection](../library/binary/Decision.lean) has its own type, independent of the supplied sample. One permitted rival rules out agreement at the selected answer. Two different readings rule out agreement at any answer. An empty domain has vacuous agreement and fails existence. An unproved obligation has none of these meanings.

### Exactly when a substitution exists

**Proved in Lean.** Fix two [binary systems](../library/binary/Certificates.lean) with the same output width and assume the previous one uniquely determines `a`. Write `range(s)` for every value of its affine reader on **all** input vectors, including those ruled out by its equations. [The range theorem](../experiments/maintenance/Range.lean) gives an equivalence at arbitrary finite widths.

- There exist matrices `D` and `C`, a shift `z` and a current witness that pass [`checkMap`](../library/binary/Change.lean).
- The new system uniquely determines `a` and `range(new)` is a subset of `range(old)`.

For necessity, an accepted substitution sends every new input to an old input with the same reading. The earlier transfer theorem handles feasibility. For sufficiency, construct a matrix `B` for any binary matrix `A` such that `A B A = A`. Process the columns one at a time. If `A B` fails to fix a column, a coordinate of its error supplies a linear correction that vanishes on all columns already fixed. This needs no choice axiom.

Call the two readers `F y + u` and `G x + v`. Take `B` for `F` and set `D = B G`. Subtracting the readings at an input and at zero shows that `F D = G`. Choose the shift so that the new witness maps to an old witness. Agreement on the new feasible set forces `G` to take equal values on any two inputs with equal equation products. Applying the same matrix construction to the new equation matrix then supplies `C`, including the required right sides.

The same proof file gives three independent equivalences. A witness with factoring rows exists exactly for a true unique answer. A feasible witness with a changing direction exists exactly for conflicting readings. A row combination proving `0 = 1` exists exactly for an empty system. Apply this to the unrestricted reader at a proposed value to obtain a separating parity exactly when that value lies outside its range. Thus a true single-system guarantee always has a direct factor even when the earlier reader cannot represent it. These statements concern finite binary systems. They do not verify a Python search procedure, input parser, budget or physical observation. No verifier profile imports the converse proofs. [The audit](../tests/Change.lean) replays them separately.

### Can a map send a chosen input to a chosen predecessor?

Suppose some substitution passes `checkMap`. Fix one current input `s` and one earlier input `t`. [`prescribe`](../experiments/maintenance/Range.lean) proves that a passing substitution with `D s + z = t` exists exactly when the following tests hold.

1. Both inputs give the same reading, even if their equations fail.
2. If `s` is permitted now, `t` was permitted earlier.

Let `w` be the image of `s` under the given map. Equal readings make `w + t` invisible to the old reader. If `s` is permitted, `w` and `t` both satisfy the old equations, so adding `w + t` everywhere preserves them. Otherwise pick a current equation that fails at `s`. Add `w + t` multiplied by that equation's residual. The correction is affine, vanishes on every permitted input and takes `s` to `t`. The proof also updates the coefficients that express old residuals in terms of current ones.

Take `s = 0` and `t = 0`. An affine map fixes zero exactly when it is linear. [`linearMap`](../experiments/maintenance/Range.lean) adds two tests to the range criterion. The reader offsets must agree. If the new right side is zero, the old one must also be zero. Either test can fail on its own.

On the [literal example](../contracts/changes/registry-map.json), `01000010` can map to itself or to the author's earlier witness `01010010`. Changing just the shift to `00010000` realizes the second choice. Both give bank `010`. A [packet test](../tests/test_change.py) audits both and rejects each packet against the other source. A preservation claim does not determine the history of a particular input.

The theorem prescribes **one** image. For example, take unrestricted two-bit inputs and constant equal readings. Any one pair is possible. Sending `00`, `01` and `10` to zero forces `11` to zero as well. The four individual choices need not fit one map.

### Can one map explain several records?

Fix a valid affine substitution, an equation map and a current witness. To prescribe images for a list of feasible current inputs, first check feasibility of the requested images and equality of the readings. Augment each input with a constant 1. The proof puts it in the first coordinate. Every linear relation among the augmented current inputs must hold among their images. [Simultaneous interpolation](../experiments/handoff/History.lean) proves the joint criterion. In a [finite comparison](../experiments/handoff/RESULTS.md#what-the-algebra-permits) 1,152 lists passed the individual checks and failed the joint one. Even a common map needs separate provenance to establish an actual recorded history.

Two affine maps that agree on the selected points agree on their entire affine span. The `determine` theorem in the same file takes any representation of the augmented input as a linear combination of the selected augmented inputs. Applying either map to that combination gives the same value. The [point checker](CHANGE.md#check-several-inputs-against-one-map) compares the rank of the augmented samples minus one with the number of free current columns. It gives an example outside the span when the dimensions differ. The rank computation itself remains advisory.

The `oddImages` and `pairCheck` theorems give a separate [observation test](CHANGE.md#prove-the-correspondence-in-entalith). Put the selected current and earlier words in the columns of `X` and `Y`. A single equation requires an odd XOR selector `t`. Check `A' X t = b'` and `D X t + z = Y t`. Necessity follows by summing the requested affine equations an odd number of times. For sufficiency, each unit selector recovers an individual pair. The generated observation projects the selector onto `X t`, together with slices of `Y t` as room permits. An identity row on each earlier slice computes the difference bit. The kernel checks the resulting factors and a witness. It never needs the algorithm that found the map.

On the literal example both possible current bytes may map to either of two earlier bytes. The [packet tests](../tests/test_change.py) exercise all four functions. On the join, the permitted inputs have dimension four. Starting with the recorded word `e91` (hexadecimal), four more independent choices suffice to determine a map on the sixteen feasible words. The additional choices are mathematical controls. The tests compare the identity with a constant map, which agree at `e91`. A fourth point chosen as the XOR of three others cannot have an image different from the XOR of their images.

### Which prior premise did a conflict lose?

A new [deletion theorem](../experiments/handoff/Deletion.lean) starts with a checked earlier factor and one output bit. Every valid combination for that bit must use a given equation occurrence exactly when deleting that occurrence admits two feasible inputs with different values of the bit. The criterion counts occurrences, including duplicates. This differs from asking which rows separate a particular pair. In the [join example](../experiments/handoff/WALKTHROUGH.md#challenge-the-same-packet) the earlier proof needs rows 2 and 6, and the submitted pair differs on row 6 alone.

**Proved in Lean.** Consider the same input coordinates and a single reading bit whose linear part stays fixed. The two systems can have different equations, right sides and reader offsets. For any checked prior factor, write `J` for the row **occurrences** selected by its mix for that bit. Compare two current inputs `x` and `y`.

- [`differenceParity`](../experiments/maintenance/Dependency.lean) says the two readings differ at that bit exactly when an odd number of rows in `J` have different left sides on `x` and `y`. The affine constant cancels.
- [`missingPremise`](../experiments/maintenance/Dependency.lean) assumes the inputs are both currently feasible and their readings differ at that bit. At least one such selected occurrence cannot be made from any XOR of current equation rows. Every combination of current left sides gives the same value on these two inputs. No old witness need survive.

A renamed or absent row alone says little. Suppose the old equations were `u = 0` and `v = 0` and the reader was `u XOR v`. Replace both equations by `u XOR v = 0`. Neither original row is available by itself. Both distinguish the new inputs `00` and `11`, so the parity is even and agreement survives. With a changed reader or column interpretation, establish the correspondence first. The result identifies a dependency in that proof for that pair. It need not be the only cause or a minimal repair. [Inspect both earlier proofs](../experiments/maintenance/DIAGNOSIS.md) for each edit.

### When could extra premises restore an answer?

**Proved in Lean for a separate question.** [Three lemmas](../experiments/maintenance/Premises.lean) use the same `Projection.Unique` as a recovery contract. Fix the current domain, a reader with decidable output equality and a requested answer. A finite list of IDs selects Boolean tests on inputs. Requiring their conjunction restricts the current domain. An ID can name an occurrence of an earlier equation with its right side. A rival is a current input whose reading differs from the answer.

1. `sufficient` characterizes a working selection. Some input must survive. Every rival must fail at least one selected test.
2. `selectable` characterizes the existence of **any** working subset. There must be a current input with the desired reading such that, for every rival, some available test passes that input and rejects the rival. The same input must work throughout. To construct a selection, take all tests that input passes. Requiring every available test could leave no input.
3. `irredundant` starts with a working selection and a finite enumeration of current inputs. With decidable ID equality, the selection is inclusion-minimal exactly when each selected ID has a rival that passes all other selected tests. A different inclusion-minimal selection may use fewer tests.

The [finite examples](../experiments/maintenance/DIAGNOSIS.md#what-would-an-extra-premise-buy) show why the rows used in a particular proof and the smallest sufficient conditions can differ. This is a statement about stricter models. Each added test needs independent justification before use as a premise about a real program.

## Table observations

An [encoder](CODEBOOK.md) can mix arbitrary byte substitution with a nonlinear spelling rule. A table `T` gives 256 mapped bytes, 256 fixed-width spellings and 256 measured returns. For every original input `i` let `j` be its mapped byte. The [provider proof](../library/codebook/Contract.lean) requires the first returned byte to equal `j` and all remaining bytes to equal spelling `j`. It covers even the inputs that a particular consumer never sees.

A query retains some bits of the spelling and asks about a bit mask on the **original** input. Under the provider proof, testing the returned bytes is equivalent to testing the spelling after substitution. The mask may be chosen after certification. There are three possibilities.

- Some input matches and every matching input has projection `v`. A `unique` proof supplies a matching witness and checks the common value over the full domain.
- Two matching inputs have different projections. A `conflict` proof supplies both and rules out every candidate common value.
- No input matches. Neither form can succeed. Deriving a universal statement on an empty set would miss the existence requirement.

The [evidence equivalence](../experiments/projects/Decisions.lean) states this for the actual Boolean checks. For any typed table and query, a successful provider check and suitable octet witnesses for the requested route exist exactly when the contract holds. A separate [expression proof](../experiments/projects/TableReadback.lean) checks the ordering and identity of the data passed to the proposition.

An [ordinary observation contract](../experiments/application/README.md#from-a-finite-table-to-the-contract) can suffice for a particular masked observation. The separate transfer requires that the set of matching inputs is exactly the solution set of the supplied equations and that the projected answers agree. It gives an equivalence for each proposed answer. It need not make the encoder affine. The full table obligation is additional. Both claims assume an independently selected table. The [build and collection checks](../experiments/application/registry/README.md#rebuild-and-compare) test that assumption on fixed executions.

## Publication safety

A report for the right job arrives late, after the exposure changed from 17 to 18. The left job already reported 00 for 18. Accepting the earlier right report would incorrectly allow 00. The [protocol](../review/Protocol.lean) discards that report. The [mutated transition](../tests/Protocol.lean) accepts it and reaches an unsafe state in four events.

```sh
python3 tools/replay.py protocol examples/protocol.ent
```

**Proved in Lean 4.36.0** with `propext` and `Quot.sound`. The [reviewed goal](../review/Publication.lean) requires an actual path to issuance and safety for every finite path. Each event reports an exposure, job and proposed byte. The receiver checks the exposure and a fixture-specific expected value. An advance from 17 to 18 clears both slots. A paused computation cannot issue. While running, it may issue only when both stored values exist and agree.

| Exposure | Left job | Right job | Result with both current reports |
| --- | --- | --- | --- |
| 17 | 00 for the lower witness | 00 on the pending region, including the twin | Issue 00 |
| 18 | 00 for the left word | 11 for the rival | No agreement |

The [plan](../examples/protocol.ent) uses the state invariant and the two branch proofs. First, `Genuine` requires every stored report to be current and correct throughout its region, including on paths that never issue. Next, `Published` requires two agreeing values and a feasible world. For **each** feasible world there must be a current report for a region containing it. The [proof](../proofs/Publication.lean) uses the coverage and partition laws to select that report, then derives the byte from its regional guarantee. The separate static result `Reader.GlobalBytes` cannot discharge this obligation.

The [controls](../tests/Protocol.lean) reject premature publication with empty slots, a stale report even when values agree, and a current report with false content. This is a protocol for two fixed jobs with proved expectations. Computing the summaries from a live search remains open.

The [general rule](../library/Protocol.lean) takes proven covers of the state and event types. It checks containment of every initial state, closure under every event from every invariant state, and permission at every invariant state. Induction over reachability supplies the invariant to the safety rule through `Holds.discharge`. This places no bound on the number of steps. The goal does not mention a proposed enumeration or invariant.

The [fixture](../proofs/Protocol.lean) covers 150 states and 13 events. Each slot has five possibilities including absence. The invariant admits 17 states. All 17 have constructive paths, including one issued state. The remaining 133 are unreachable. A [separate enumeration](../tests/protocol_oracle.py) checks all 1,950 transitions and recomputes reachability from the initial state. An indefinitely idle execution refutes unconditional progress. Reusing the guard while adding a third job permits issuance with that job pending. The stronger claims are refuted in Lean and rejected as alternate replay goals. This two-job model leaves scheduling code, host ordering, repeated epochs and fairness outside the proof. A [separate executable controller](#the-reservation-invariant) now covers one scheduling discipline.

## Execution claims

For the [specified Wasm fragment](TARGET.md#supported-binary-grammar), decoding and instantiation are separate judgments. The bytes identify a well-typed program. Installation must also produce an initial state with the required layout. An [execution derivation](../library/wasm/Execution.lean) relates a prestate and two operands to a normal return or a trap, its actual memory and its operation count. A budget belongs to the evaluator. An exhausted run establishes neither result.

A [two-call claim](../library/wasm/Contract.lean) requires a normal first call on every ready state. For **every** permitted change of its output memory, readiness must hold again and a normal second call must exist for every next pair of arguments. The [frame proof](../proofs/Invocation.lean) is a distinct obligation. The external contract also has an initial-state witness.

A [trace](../library/wasm/Trace.lean) instead fixes a new instance and a sequence of events. It requires a path through the exact outcomes and host transitions in that order. A trap advances the trace with the memory at the fault. The caller can continue. In the [boundary example](LANGUAGE.md#write-an-execution-trace) this exposes an earlier store. A single successful trace leaves all other inputs and histories unquantified.

## Numerical and temporal extensions

**Proved for the pair sampler and the single-lease search in Lean 4.36.0.** The [replay tests](../tests/test_sampling.py) check dependencies under the strict policy allowing `propext` and `Quot.sound`. The [walkthrough](SAMPLING.md) traces one decision. The definitions below explain which parts generalize.

### A bound in eighths of a code

A [candidate](../library/sampling/Mean.lean) supplies whole-code inputs x and y between 0 and 255. Its ideal readings u and v use quarter codes from 0 through 1,020. Each ideal must be within one quarter of the corresponding actual input. Thus both (u, v) and (4x, 4y) lie in the domain and are at most one unit apart in the maximum norm on quarter codes.

The ideal mean in **eighths** is u + v. Its Lipschitz constant in these units is 2. The sampler rounds the actual mean to a whole code with ties upwards and returns twice that integer in **half codes**. For r = 2 floor((x + y + 1) / 2), the rounding stage adds either 0 or 4 eighths to 4x + 4y.

[`Quantitative.compose`](../library/Quantitative.lean) requires both domain memberships, a bound on the first approximation and stability on that domain. If the second stage can err down by d and up by h, composition adds K times the first error to **both** limits. Here the result is

$$
u+v-2 \leq 4r \leq u+v+6.
$$

The Lean definition uses addition on both sides to avoid truncated subtraction. The symmetric choice weakens the lower bound to u + v − 6. [Sharp examples](../tests/Sampling.lean) attain both directional limits. With (1, 2) and ideals (3, 7), r is 4 and 4r exceeds the ideal by 6. A five-eighth limit can lose a real witness.

### Which values can be returned

The proved sampler returns an even number of half codes on every calibrated input. In eighths the result is a multiple of eight. A candidate survives `narrow` if and only if its error interval and the observed band, scaled by four, share such a multiple. For example, [82, 90] and [76, 84] overlap but share no multiple of eight. A surviving value can still be spurious. Only an exact hit supplies a witness.

For a positive stride d, let m be the smaller of the two upper endpoints. The largest possible multiple is ⌊m/d⌋d. It suffices to compare it with both lower endpoints. [`gridOverlap_iff`](../library/Quantitative.lean) proves this criterion for any positive stride. [`possible_iff` and `covers`](../library/sampling/Mean.lean) instantiate it and show every admitted return survives. `possible_congr` proves that bands allowing exactly the same even codes keep the same candidates for a fixed screen. This does not identify two distinct reviewer inputs. [The comparison](../experiments/sampling/README.md#what-if-only-the-endpoints-change) measures how much the spacing matters.

### From bytes to possible worlds

The [program theorem](../library/sampling/Program.lean) starts from the exported code and initialized memory of an independently supplied image. A successful match connects the marked bytes to the binary grammar. The [symbolic interpreter](../library/wasm/Linear.lean) works over decoded code with empty setup and block lists. It propagates expressions of the form `a·x + b·y + k` through `local.get` of an argument, `i32.const` and `i32.add`. The final `i32.and` must consume exactly two expressions. `Masked.sound` proves the actual execution of every recognized body, for all i32 arguments and memories. It evaluates both expressions modulo 2³² and returns their bitwise AND, preserving memory.

The sampler accepts either ordering of a sum with coefficients (1, 1) and bias 1, and a constant mask whose low nine bits equal 510. Intermediate additions can wrap. After normalization the sum x + y + 1 lies in 1–511 on the admitted domain. Higher mask bits have no effect. For example, masking by 510 and clearing just the low bit agree on byte inputs. At (256, 256) they return 0 and 512 respectively. For any memory and calibrated pair, the unbudgeted execution returns normally and gives r with the bound above. An out-of-domain input may have the same masked result as a valid one. The checker therefore requires calibration of every row before using the proof.

These conditions suffice for acceptance. An [independent proof](../tests/Sampling.lean) gives a case the recognizer misses. Replace the bias 1 by 513 while keeping mask 510. Adding 512 preserves the low nine bits even across i32 wraparound. The mask discards every higher bit. `SampleTests.conservative` proves both rejection and the full `Implements` guarantee for this code.

[`Feasible`](../library/sampling/Contract.lean) requires membership in the declared table at the chosen epoch and a normal execution returning inside the observed band. Existence gives one direction of the equivalence with the exact arithmetic test. Uniqueness of execution gives the other. This equivalence justifies both adding a witness and excluding a rival. The one-way interval enclosure alone would justify only exclusions.

The external `Contract` includes admissibility, a linked program and an answer over these feasible worlds. A schedule, a bound selection and the number of remaining credits appear only in evidence. Direct exclusion checks exact feasibility, including existence for a unique answer. No program provenance, compiler correctness, floating-point rounding, sensor calibration in the physical world or completeness of the supplied table follows.

### The reservation invariant

The [controller](../library/search/Scheduler.lean) starts with the reviewer's credit balance and one empty slot. Its separate inductive model counts issued tickets upwards. Abstract a controller by subtracting the balance from the budget, preserving the slot, pause bit and settlement counts. A reachable state satisfies

$$
\mathrm{issued} = \mathrm{finished} + \mathrm{cancelled} + \mathrm{live} \leq \mathrm{budget},
$$

where live is 0 or 1. A live ticket has the current epoch and serial, and is attached to the first candidate of the front region. Only that ticket, including its owner, can cancel or submit. Reissuing the same region consumes a new serial. Cancellation never refunds a credit.

[`Search.simulation`](../library/search/Machine.lean) relates each attempted event on an invariant state with a sound screen to an inductive step between the two abstractions. The new concrete state preserves the balance, attachment and coverage conditions. A bad submission changes neither the queue nor the lease. The interactive function stutters on refusal. Strict replay stops at the refusal. `preserved` extends to every successful finite list. `cancelled` proves that no later submission using the cancelled ticket can succeed after any finite sequence of further attempts in this run.

### Coverage at a pause

The [frontier](../library/search/Frontier.lean) starts with the entire list pending. The seen list supplies L. Its union with all pending groups supplies U. A split constructs both pieces, a successful witness moves a feasible singleton into L, an exact prune requires no hit in the group and a summary keeps exactly the IDs passing its sound screening test. The controller retains a reserved group in U. Pause, resume and cancellation leave both sets intact.

[`Frontier.sound` and `complete`](../library/search/Decision.lean) characterize the results forced by [the two endpoints](#what-the-bounds-determine). If `infer` returns nothing, no answer is forced using those bounds alone. A separate publication condition can keep a result open while a ticket is live, even if the bounds suffice. Work may remain pending after a decision. A conflict needs two witnessed outputs. A proof of inconsistency requires emptiness.

A particular request can already be false. [`permits_iff`](../library/search/Decision.lean) characterizes the existence of some W with L ⊆ W ⊆ U satisfying the request.

| Requested result | Condition for some W | One suitable W |
| --- | --- | --- |
| Unique byte b | U contains a candidate for b and every member of L gives b | All members of U giving b |
| Conflict | U contains two different outputs | U |
| Inconsistency | L is empty | L |

`settled_iff` proves that a request is settled exactly when it holds for every such W or fails for every such W. With coverage and no live ticket, `resolve` requires the affirmative case. [`refuted`](../library/sampling/Contract.lean) proves that a failed final match after settlement excludes the external contract. An invalid ticket or unsupported implementation alone cannot establish that negation. A rejection issues no proof packet. The [reference proof](../experiments/sampling/Reference.lean) exhibits this distinction at the pause.

This simulation covers the executable Lean transition used by the [producer](../producer/Search.lean) and verifier. It assumes a single serialized history at a fixed epoch. It does not order independent processes, authenticate owners or prove progress, fairness, host cancellation, restart uniqueness across new histories or a bound on elapsed time. Probabilistic error accounting would also need conditional bounds given the earlier choices.
