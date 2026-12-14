import library.binary.View
import proofs.Affine

/- A reference for the authored observation. The frontend never loads this
   module. Keep the historical system and certificate independently written. -/
namespace Reference
open Entalith Entalith.Observation

def left : Source := ⟨17, 17, 3, [3, 6], 1, ⟨[5, 6], 1⟩⟩
def right : Source := ⟨17, 18, 2, [1, 2], 3, ⟨[1, 2], 0⟩⟩
def literal : Map := ⟨[1, 2], 0⟩
def inverted : Map := ⟨[1, 2], 3⟩

private theorem pair {X : Type} (f g : Fin 2 → X)
    (a : f 0 = g 0) (b : f 1 = g 1) : f = g := by
  funext i
  match i with
  | ⟨0, _⟩ => exact a
  | ⟨1, _⟩ => exact b
  | ⟨n+2, h⟩ => exact False.elim (Nat.not_lt_of_le (Nat.le_add_left 2 n) h)

theorem original : left.system = Affine.fixed := by
  have eqs : left.system.a = Affine.fixed.a := pair _ _ rfl rfl
  have outs : left.system.f = Affine.fixed.f := pair _ _ rfl rfl
  change Binary.System.mk _ _ left.system.a _ left.system.f _ = _
  rw [eqs, outs]
  rfl

theorem sameClaim : Raw left 0 ↔ Affine.Fixed := by
  unfold Raw
  rw [original]
  have zero : bits 2 0 = Binary.zero := pair _ _ rfl rfl
  change Binary.Identified _ _ ∧ Projection.Unique _ _ (bits 2 0) ↔ _
  rw [zero]
  exact Iff.rfl

theorem usingOriginal : Raw left 0 :=
  sameClaim.mpr (certify _ _ _ Affine.factorCheck Affine.fixed Affine.combination Affine.combined)

theorem twoViews : Contract 17 2 0 [⟨left, literal⟩, ⟨right, inverted⟩] :=
  agree _ _ _ _ _ (cons _ _ _ _ _
    (observe _ _ _ _ _ _ usingOriginal rfl)
    (cons _ _ _ _ _
      (observe _ _ _ _ _ _ (certified right 3 ⟨17, 18, 3, [1, 2]⟩ rfl) rfl)
      (nil _ _ _)))

/-- The two feasible words differ, although their public parity is fixed. -/
def swapped : Branch := ⟨⟨6, 20, 2, [3], 1, literal⟩, ⟨[3], 0⟩⟩

theorem rawNotFixed (p : Nat) : ¬ Raw swapped.source p := by
  let s := swapped.source.system
  have conflict : Projection.Conflict s.feasible s.output := by
    refine ⟨bits 2 1, bits 2 2, Binary.equal rfl, Binary.equal rfl, ?_⟩
    intro eq
    have different := congrFun eq ⟨0, by decide⟩
    change true = false at different
    contradiction
  exact fun h => conflict.excludes _ h.2

theorem publicParity : Contract 6 1 1 [swapped] :=
  agree _ _ _ _ _ (cons _ _ _ _ _
    (certifiedView _ _ _ swapped ⟨6, 20, 1, [1]⟩ rfl) (nil _ _ _))

/-- One feasible alternative suffices. Neither dropping the second
    branch nor postulating a witness for it would prove this goal. -/
def live : Branch := ⟨⟨5, 1, 1, [1], 1, ⟨[1], 0⟩⟩, ⟨[1], 0⟩⟩
def dead : Branch := ⟨⟨5, 2, 1, [1, 1], 2, ⟨[1], 0⟩⟩, ⟨[1], 0⟩⟩

theorem present : Aligned 5 1 1 live :=
  certifiedView _ _ _ live ⟨5, 1, 1, [1]⟩ rfl

theorem vacant : Vacant 5 1 dead := refuted _ _ dead 5 3 rfl

theorem mixed : Contract 5 1 1 [live, dead] :=
  agree _ _ _ _ _ (cons _ _ _ _ _ present (consVacant _ _ _ _ _ vacant (nil _ _ _)))

theorem lateSample : Contract 5 1 1 [dead, live] :=
  agree _ _ _ _ _ (consVacant _ _ _ _ _ vacant (cons _ _ _ _ _ present (nil _ _ _)))

theorem noneFeasible (answer : Nat) : ¬ Contract 5 1 answer [dead] :=
  noAnswer _ _ _ _ (consVacant _ _ _ _ _ vacant (nil _ _ _))

end Reference
