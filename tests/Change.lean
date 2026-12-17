import audit.Kernel
import library.binary.Decision
import experiments.maintenance.Range
import experiments.maintenance.Dependency
import experiments.maintenance.Premises

/- Replay the general lemmas even when a particular example can take a
   shorter path. Also keep failures of three tempting stronger statements. -/
open Lean Entalith Entalith.Audit Projection

example : ¬ Unique (fun _ : Bool => False) id false := by
  rintro ⟨⟨_, bad⟩, _⟩
  exact bad

example : Unique (fun x : Bool => x = false) id false ∧
    Conflict (fun _ : Bool => True) id :=
  ⟨⟨⟨false, rfl⟩, fun _ h _ => h⟩, false, true, trivial, trivial, Bool.false_ne_true⟩

example : Conflict (fun _ : Bool => True) id ∧
    Unique (fun _ : Bool => True) (fun _ => false) false :=
  ⟨⟨false, true, trivial, trivial, Bool.false_ne_true⟩, ⟨false, trivial⟩, fun _ _ _ => rfl⟩

-- An old reading on {0, 1} gives only the kept case 1 on {1, 2}.
example (f : Nat → Bool) (h : Unique (fun i => i = 0 ∨ i = 1) f false)
    (fresh : f 2 = false) : Unique (fun i => i = 1 ∨ i = 2) f false := by
  apply Projection.Change.extend (r := Eq) (kept := fun i => i = 1)
    (extra := fun i => i = 2) h ⟨1, .inl rfl⟩ (fun _ hi => hi)
  · exact fun i hi => ⟨i, .inr hi, rfl⟩
  · intro i j _ _ eq old
    subst j
    exact old
  · intro i hi _
    subst i
    exact fresh

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `library.binary.Decision},
                             {module := `experiments.maintenance.Range},
                             {module := `experiments.maintenance.Dependency},
                             {module := `experiments.maintenance.Premises}] {}
  let roots := #[
    ``Projection.Change.extend, ``Projection.Change.restrict, ``Projection.Change.empty,
    ``Projection.Change.conflict, ``Projection.Change.recode,
    ``Binary.Change.reorderRows, ``Binary.Change.carryFactor, ``Binary.Change.reuse,
    ``Binary.Change.factors, ``Binary.Change.directions, ``Binary.Change.contradictions,
    ``Binary.Change.separated, ``Binary.Change.representable,
    ``Binary.Change.prescribe, ``Binary.Change.linearMap,
    ``Binary.Change.differenceParity, ``Binary.Change.missingPremise,
    ``Projection.Premises.sufficient, ``Projection.Premises.selectable,
    ``Projection.Premises.irredundant,
    ``Observation.Recode.apply, ``Observation.Decision.excludes,
    ``Observation.Decision.ambiguous, ``Observation.Decision.impossible,
    ``Observation.Decision.empty, ``Observation.Decision.conflict, ``Observation.Decision.different]
  let .ok ds := dependencies env roots | throw (IO.userError "missing change theorem")
  for ax in forbiddenAxioms ds do
    throw (IO.userError s!"unexpected axiom via {explainAxiom ds roots ax}")
  discard (replayClosure ds)
  IO.println s!"{roots.size} change theorems, {ds.size} declarations, {axiomNames ds}"
