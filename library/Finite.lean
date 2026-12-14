namespace Entalith.Finite

/-- A bounded sweep. Each positive bit provides evidence for the indicated index. -/
def below (p : Nat → Bool) : Nat → Bool
  | 0 => true
  | n + 1 => p n && below p n

theorem of_below {p : Nat → Bool} {n : Nat} (ok : below p n = true) :
    ∀ i, i < n → p i = true := by
  induction n with
  | zero => exact fun i h => False.elim (Nat.not_lt_zero i h)
  | succ n ih =>
    obtain ⟨last, prior⟩ := Bool.and_eq_true_iff.mp ok
    intro i hi
    rcases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ hi) with rfl | lt
    · exact last
    · exact ih prior i lt

def all {n : Nat} (p : Fin n → Bool) : Bool :=
  below (fun i => if h : i < n then p ⟨i, h⟩ else false) n

theorem of_all {n : Nat} {p : Fin n → Bool} (ok : all p = true) (i : Fin n) :
    p i = true := by
  unfold all at ok
  have h := of_below ok i.val i.isLt
  rwa [dite_eq_left i.isLt] at h

end Entalith.Finite
