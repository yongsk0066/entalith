import review.Sensor

namespace Sensor
open Entalith.Core Entalith.Projection

def center (x : Nat) := x = 42
def interval (x : Nat) := 40 ≤ x ∧ x ≤ 44
def low (x : Nat) := 40 ≤ x ∧ x ≤ 42
def high (x : Nat) := 43 ≤ x ∧ x ≤ 44

def LowSafe := Holds (agreement low alarm true)
def HighSafe := Holds (agreement high alarm true)

theorem lowSafe : LowSafe := fun _ h _ => decide_eq_true h.1

theorem highSafe : HighSafe :=
  fun _ h _ => decide_eq_true (Nat.le_trans (by decide : 40 ≤ 43) h.1)

theorem status (below : LowSafe) (above : HighSafe) : Status := by
  have lift : ∀ x, center x → plausible x := by
    intro x hx
    unfold center at hx
    subst x
    exact ⟨by decide, by decide⟩
  have cover : ∀ x, plausible x → interval x :=
    fun _ h => ⟨Nat.le_trans (by decide : 40 ≤ 41) h.1, Nat.le_succ_of_le h.2⟩
  have parts : ∀ x, interval x → low x ∨ high x := by
    intro x hx
    cases Nat.lt_or_ge x 43 with
    | inl lt => exact .inl ⟨hx.1, Nat.le_of_lt_succ lt⟩
    | inr ge => exact .inr ⟨ge, hx.2⟩
  have h := covered (observe := alarm) (answer := true) lift cover parts ⟨42, rfl⟩ below above
  exact ⟨h.1, fun x hx => h.2 x hx trivial⟩

end Sensor
