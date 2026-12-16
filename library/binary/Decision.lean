import library.binary.Sample
import library.binary.Recode

namespace Entalith.Observation
open Binary Projection Probe

inductive Question where
  | preserve | different | conflict | empty

/-- The reviewer chooses one proposition. A failed attempt at one of
    them says nothing about the others. Evidence is absent from the type. -/
def Decision (q : Question) (epoch width answer : Nat) (branches : List Branch) : Prop :=
  match q with
  | .preserve => Contract epoch width answer branches
  | .different => ∃ x, permitted epoch branches x ∧ display width x ≠ bits _ answer
  | .conflict => Conflict (permitted epoch branches) (display width)
  | .empty => ¬ ExistsIn (permitted epoch branches)

namespace Decision

variable {epoch width answer : Nat} {branches : List Branch}

theorem excludes (h : Decision .different epoch width answer branches) :
    ¬ Contract epoch width answer branches := by
  obtain ⟨x, hx, diff⟩ := h
  exact fun u => diff (u.2 x hx trivial)

theorem ambiguous (h : Decision .conflict epoch width answer branches) (v : Nat) :
    ¬ Contract epoch width v branches :=
  Conflict.excludes h (bits width v)

theorem impossible (h : Decision .empty epoch width answer branches) (v : Nat) :
    ¬ Contract epoch width v branches :=
  fun u => h u.1

def differs (epoch width answer : Nat) (branches : List Branch) (p : Point) : Bool :=
  check epoch width branches p && !same (bits width p.value) (bits _ answer)

theorem different (epoch width answer : Nat) (branches : List Branch) (p : Point)
    (ok : differs epoch width answer branches p = true) :
    Decision .different epoch width answer branches := by
  obtain ⟨valid, diff⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨x, hx, value⟩ := Probe.sound valid
  refine ⟨x, hx, ?_⟩
  intro eq
  rw [value.symm.trans eq, same_self] at diff
  contradiction

def distinct (epoch width : Nat) (branches : List Branch) (p q : Point) : Bool :=
  check epoch width branches p && check epoch width branches q &&
  !same (bits width p.value) (bits _ q.value)

theorem conflict (epoch width : Nat) (branches : List Branch) (p q : Point)
    (ok : distinct epoch width branches p q = true) (answer : Nat) :
    Decision .conflict epoch width answer branches := by
  obtain ⟨both, diff⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨left, right⟩ := Bool.and_eq_true_iff.mp both
  obtain ⟨x, hx, v⟩ := Probe.sound left
  obtain ⟨y, hy, w⟩ := Probe.sound right
  refine ⟨x, y, hx, hy, ?_⟩
  intro eq
  rw [v.symm.trans (eq.trans w), same_self] at diff
  contradiction

def vacant (epoch width : Nat) : List Branch → List Nat → Bool
  | [], [] => true
  | b :: bs, m :: ms => refutes epoch width b epoch m && vacant epoch width bs ms
  | _, _ => false

private theorem absent (epoch width answer : Nat) (bs : List Branch) (ms : List Nat)
    (ok : vacant epoch width bs ms = true) : Covered epoch width answer bs false := by
  induction bs generalizing ms with
  | nil =>
    cases ms with
    | nil => exact Observation.nil _ _ _
    | cons => contradiction
  | cons b bs ih =>
    cases ms with
    | nil => contradiction
    | cons m ms =>
      have ⟨first, rest⟩ := Bool.and_eq_true_iff.mp ok
      exact consVacant epoch width answer b bs (refuted _ _ _ _ _ first) (ih ms rest)

theorem empty (epoch width : Nat) (branches : List Branch) (mixes : List Nat)
    (ok : vacant epoch width branches mixes = true) (answer : Nat) :
    Decision .empty epoch width answer branches := by
  intro live
  have eq := (absent epoch width answer branches mixes ok).1.mpr live
  nomatch eq

end Decision
end Entalith.Observation
