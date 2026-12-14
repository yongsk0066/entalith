# The standalone Core

Use a proof of an integer bound for a smaller range by giving a proof of inclusion. To drop an assumption, supply evidence for it at every new input. This is the public Lean library. The application examples and the file reader live outside its import graph. The Core sources are unchanged from 0.0.1. The [new proofs](VALIDATION.md) use these same interfaces.

## Build and check

Use the toolchain in [lean-toolchain](../lean-toolchain) with elan. Lake needs no third-party packages. The [package configuration](../lakefile.toml) lists both licenses and opts out of [Reservoir indexing](https://lean-lang.org/doc/reference/4.36.0/Build-Tools-and-Distribution/Lake/) during the prototype stage.

```sh
lake build
lake env lean -DautoImplicit=false -DwarningAsError=true tests/Core.lean
lake env leanchecker --fresh --verbose Entalith
```

The last command replays the library and its imports from an empty environment with Lean's own kernel. It can take longer than elaboration. It does not establish an independent implementation of type theory or the intended meaning of a model.

To check isolation from a committed revision, copy only the package and its tests to a fresh directory. This is also a way to test the library when no application checkout is available.

```sh
core=$(mktemp -d)
git archive HEAD Entalith Entalith.lean lakefile.toml lake-manifest.json lean-toolchain LICENSE-APACHE LICENSE-MIT tests/Core.lean | tar -xf - -C "$core"
(cd "$core" && lake build && lake env lean -DautoImplicit=false -DwarningAsError=true tests/Core.lean && lake env leanchecker --fresh --verbose Entalith)
```

## A first restriction

```lean
import Entalith
open Entalith.Core

def small : Claim Nat :=
  ⟨fun n => n ≤ 3, fun _ => True, fun n => n ≤ 3⟩

theorem bound : Holds small := fun _ h _ => h

example : Holds ⟨fun n : Nat => n = 1, fun _ => True, fun n => n ≤ 3⟩ := by
  apply bound.restrict
  intro n eq
  subst n
  exact Nat.le_succ_of_le (Nat.le_succ 1)
```

[Core tests](../tests/Core.lean) include the counterexample at four and a disallowed assumption removal. A proof of a conditional guarantee can be vacuous. For decisions about observed inputs, require a witness separately.

## Checked interfaces

| Interface | Required argument | Consequence |
| --- | --- | --- |
| [Claim, Holds and Realized](../Entalith/Core/Claim.lean) | Domain, assumptions and guarantee on one typed subject | Universal validity and existence are distinct propositions |
| M1, Entails.trans and entailment_sound | For each applicable destination input, source applicability and implication of the destination guarantee | Compose these obligations and carry a proof forward |
| M2, [Bridge.trans and bridge_sound](../Entalith/Core/Bridge.lean) | A related admissible abstract input for every concrete input, plus guarantee preservation | Transfer across different types, composing relations by an existential intermediate |
| M4, scope_preservation, Holds.restrict and Holds.discharge | Domain inclusion and a proof supplying premises on the retained inputs | Any remaining assumptions stay on the conclusion |
| [Rule](../Entalith/Core/Rule.lean) | Residual proposition and a reconstruction function | Compose, conjoin or index sufficient conditions |
| Checker.rule | A Boolean checker and its input-specific soundness theorem | The residual goal is the exact equality for a specific input and witness |

The library has no parser, tactic extensions, runtime foreign calls, target types, proof cache or approval policy. The generic checker interface supplies no soundness theorem for any particular binary implementation. See [semantics](SEMANTICS.md) for the mathematical interpretation.
