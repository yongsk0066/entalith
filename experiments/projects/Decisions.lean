import library.codebook.Contract

/- Characterize exactly which typed questions have certificates. The only
   import is the data model and its public evidence checks. -/
namespace Decisions
open Entalith.Codebook

private theorem allBelow {p : Nat → Bool} (n : Nat)
    (holds : ∀ i, i < n → p i = true) : every p n = true := by
  induction n with
  | zero => rfl
  | succ n ih =>
    exact Bool.and_eq_true_iff.mpr ⟨holds n (Nat.lt_succ_self n),
      ih (fun i hi => holds i (Nat.lt_succ_of_lt hi))⟩

theorem byte_iff (p : Nat → Bool) : eachByte p = true ↔ ∀ i, i < 256 → p i = true := by
  refine ⟨eachByte_sound, fun h => ?_⟩
  unfold eachByte
  apply allBelow
  intro a ha
  apply allBelow
  intro b hb
  have bound : a.succ * 16 ≤ 16 * 16 := Nat.mul_le_mul_right 16 ha
  rw [Nat.succ_mul] at bound
  exact h _ (Nat.lt_of_lt_of_le (Nat.add_lt_add_left hb _) bound)

theorem table_iff (t : Table) : consistent t = true ↔ Conforms t := by
  refine ⟨certify t, fun ok => ?_⟩
  unfold consistent
  refine (byte_iff _).mpr ?_
  intro i hi
  rw [ok i hi]
  exact Nat.beq_refl _

/-- A provider passes its table check and the reader can give arguments
    within the source language's octet bounds for the requested route. -/
def Evidence (t : Table) (q : Query) : Prop :=
  consistent t = true ∧ match q.answer with
    | some _ => ∃ i, i < 256 ∧ fixed t q i = true
    | none => ∃ i j, i < 256 ∧ j < 256 ∧ differs t q i j = true

/-- This includes empty observations. Neither a positive answer nor a
    conflict has evidence when the filter has no preimage. -/
theorem evidence_iff (t : Table) (q : Query) : Evidence t q ↔ Contract t q := by
  constructor
  · rintro ⟨check, proof⟩
    have ok := certify t check
    cases a : q.answer with
    | some value =>
      rw [a] at proof
      obtain ⟨i, _, hi⟩ := proof
      exact recover t q i ok hi
    | none =>
      rw [a] at proof
      obtain ⟨i, j, _, _, hij⟩ := proof
      exact refute t q i j ok hij
  · rintro ⟨ok, result⟩
    refine ⟨(table_iff t).mpr ok, ?_⟩
    cases a : q.answer with
    | some value =>
      rw [a] at result
      obtain ⟨⟨i, hi⟩, same⟩ := (show Recovers t q value from result)
      refine ⟨i, hi.1, ?_⟩
      rw [fixed, a]
      refine Bool.and_eq_true_iff.mpr ⟨(hit_iff ok q i).mpr hi, (byte_iff _).mpr ?_⟩
      intro j _
      cases found : hit t q j with
      | false => rfl
      | true => exact decide_eq_true (same j ((hit_iff ok q j).mp found))
    | none =>
      rw [a] at result
      obtain ⟨i, j, hi, hj, different⟩ := (show Conflict t q from result.1)
      refine ⟨i, j, hi.1, hj.1, ?_⟩
      rw [differs, a, (hit_iff ok q i).mpr hi, (hit_iff ok q j).mpr hj, decide_eq_true different]
      rfl

end Decisions
