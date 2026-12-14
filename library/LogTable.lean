import library.Polynomial

namespace Entalith.LogTable

open Polynomial

/-- One cycle and its extension suffice. The proof needs no primality assumption,
    unique logarithms, or choice of a logarithm at zero. -/
structure Laws (exp log : Nat → Nat) : Prop where
  seed : exp 0 = 1
  next : ∀ i, i < 511 → exp (i+1) = timesX 0x11D (exp i)
  inverse : ∀ x, x < 256 → x ≠ 0 → exp (log x) = x

def check (exp log : Nat → Nat) : Bool :=
  exp 0 == 1 &&
  Finite.below (fun i => exp (i+1) == timesX 0x11D (exp i)) 511 &&
  Finite.below (fun x => x == 0 || exp (log x) == x) 256

theorem sound {exp log : Nat → Nat} (ok : check exp log = true) : Laws exp log := by
  obtain ⟨left, inv⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨first, step⟩ := Bool.and_eq_true_iff.mp left
  refine ⟨Nat.eq_of_beq_eq_true first, fun i hi => Nat.eq_of_beq_eq_true (Finite.of_below step i hi), ?_⟩
  intro x hx nz
  have h := Finite.of_below inv x hx
  rcases (Bool.or_eq_true _ _).mp h with e | e
  · exact False.elim (nz (Nat.eq_of_beq_eq_true e))
  · exact Nat.eq_of_beq_eq_true e

variable {exp log : Nat → Nat}

theorem Laws.multiply (law : Laws exp log) (i j : Nat) (bound : i+j < 512)
    (b : Fin 256) (right : exp j = b.val) :
    product 0x11D (exp i) b.val = exp (i+j) := by
  induction i with
  | zero => rw [law.seed, one_left, Nat.zero_add, right]
  | succ i ih =>
    rw [Nat.succ_add] at bound ⊢
    have lt : i+j < 511 := Nat.lt_of_succ_lt_succ bound
    rw [law.next i (Nat.lt_of_le_of_lt (Nat.le_add_right _ _) lt),
      law.next (i+j) lt, ← ih (Nat.lt_trans lt (by decide))]
    exact terms_shift _ _ _ _

theorem Laws.lookup (law : Laws exp log) (a b : Fin 256) (ha : a ≠ 0) (hb : b ≠ 0)
    (bound : log a.val + log b.val < 512) :
    exp (log a.val + log b.val) = remainder 0x11D a.val b.val := by
  have left := law.inverse a.val a.isLt (fun e => ha (Fin.ext e))
  have right := law.inverse b.val b.isLt (fun e => hb (Fin.ext e))
  rw [← law.multiply _ _ bound b right, left, product_correct _ _ _ a.isLt]

end Entalith.LogTable
