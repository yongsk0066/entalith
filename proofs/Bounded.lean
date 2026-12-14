import review.Bounded
import Entalith.Core.Rule

namespace Bounded

private theorem four (p : Fin 4 → Prop) (a : p 0) (b : p 1) (c : p 2) (d : p 3) :
    ∀ x, p x :=
  Fin.cases a (Fin.cases b (Fin.cases c (Fin.cases d (fun i => Fin.elim0 i))))

theorem direct : Valid := by
  apply four
  all_goals
    intro up
    cases up
    all_goals first | exact ⟨rfl, rfl, by decide, by decide⟩ | exact ⟨rfl, rfl, by decide⟩

theorem boundaryErrors : ¬ NoError := fun all => Bool.noConfusion (all 0 false).1

def Up : Prop := ∀ x, accepts true x true (run x true)
def Down : Prop := ∀ x, accepts true x false (run x false)

theorem up : Up := four _
  ⟨rfl, rfl, by decide, by decide⟩ ⟨rfl, rfl, by decide, by decide⟩
  ⟨rfl, rfl, by decide, by decide⟩ ⟨rfl, rfl, Or.inr rfl⟩

theorem down : Down := four _
  ⟨rfl, rfl, Or.inl rfl⟩ ⟨rfl, rfl, by decide, by decide⟩
  ⟨rfl, rfl, by decide, by decide⟩ ⟨rfl, rfl, by decide, by decide⟩

def both : Entalith.Core.Rule Valid :=
  ⟨Up ∧ Down, fun pair x flag => Bool.casesOn flag (pair.2 x) (pair.1 x)⟩

theorem join (increase : Up) (decrease : Down) : Valid :=
  both.rebuild ⟨increase, decrease⟩

end Bounded
