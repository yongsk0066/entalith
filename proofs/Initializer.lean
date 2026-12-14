import proofs.Field

/- A separate arithmetic control for the source study. These are natural
   numbers. There is no extraction or Rust memory semantics in this module. -/
namespace Product.Initializer
open Entalith

def advance (modulus x : Nat) : Nat :=
  let y := x <<< 1
  if (y &&& 0x100) != 0 then y ^^^ modulus else y

def current (modulus : Nat) : Nat → Nat
  | 0 => 1
  | i + 1 => advance modulus (current modulus i)

set_option maxRecDepth 4096

private theorem step (x : Nat) (h : x < 256) :
    (x <<< 1) < 512 ∧ advance 0x11D x < 256 ∧
    advance 0x11D x = Polynomial.timesX 0x11D x := by
  have all : Finite.below (fun n => decide ((n <<< 1) < 512 ∧ advance 0x11D n < 256 ∧
      advance 0x11D n = Polynomial.timesX 0x11D n)) 256 = true := by decide +kernel
  exact of_decide_eq_true (Finite.of_below all _ h)

theorem range (i : Nat) : current 0x11D i < 256 := by
  induction i with
  | zero => exact (by decide : 1 < 256)
  | succ i ih => exact (step _ ih).2.1

theorem agrees (i : Nat) (h : i < 512) : current 0x11D i = exp i := by
  induction i with
  | zero => exact certified.seed.symm
  | succ i ih =>
    rw [current, (step _ (range i)).2.2, ih (Nat.lt_of_succ_lt h),
        certified.next i (Nat.lt_of_succ_lt_succ h)]

/-- Each loop iteration uses representable indices. Both exponent copies
    and the inverse write agree with the image at the corresponding offsets. -/
theorem writes (i : Nat) (h : i < 255) :
    let x := current 0x11D i
    x < 256 ∧ (x <<< 1) < 512 ∧ i + 255 < 512 ∧
    exp i = x ∧ x ≠ 0 ∧ exp (i + 255) = x ∧ log x = i := by
  have all : Finite.below (fun n =>
      decide (exp n ≠ 0 ∧ exp (n + 255) = exp n ∧ log (exp n) = n)) 255 = true := by decide +kernel
  dsimp only
  refine ⟨range i, (step _ (range i)).1, ?_, ?_⟩
  · exact Nat.lt_trans (Nat.add_lt_add_right h 255) (by decide)
  · rw [agrees i (Nat.lt_trans h (by decide))]
    exact ⟨rfl, of_decide_eq_true (Finite.of_below all _ h)⟩

/-- Conversely, each nonzero log slot is written at its recorded iteration. -/
theorem covers (x : Nat) (h : x < 256) (nz : x ≠ 0) :
    log x < 255 ∧ current 0x11D (log x) = x := by
  have all : Finite.below (fun n => decide (log n < 255)) 256 = true := by decide +kernel
  have lt : log x < 255 := of_decide_eq_true (Finite.of_below all _ h)
  exact ⟨lt, (agrees _ (Nat.lt_trans lt (by decide))).trans (certified.inverse x h nz)⟩

theorem boundary : exp 510 = exp 0 ∧ exp 511 = exp 1 ∧ log 0 = 0 := by decide +kernel

/-- Keeping the low part of the modulus alone leaves bit eight set. -/
theorem missingHighBit : ¬ current 0x1D 8 < 256 := by decide +kernel

end Product.Initializer
