import library.Finite
import library.wasm.Machine

namespace Entalith.Wasm

-- The standard general mask theorem uses choice in this Lean revision.
-- Prove the eight-bit specialization by bit extensionality.
theorem maskByte (x : Nat) : x &&& 255 = x % 2^8 := by
  apply Nat.eq_of_testBit_eq
  intro i
  rw [Nat.testBit_and, Nat.testBit_mod_two_pow]
  by_cases h : i < 8
  · have on := Finite.of_below (p := Nat.testBit 255) (n := 8) (by decide) i h
    simp [h, on]
  · have lt : 255 < 2^i := Nat.lt_of_lt_of_le (by decide : 255 < 2^8)
      (Nat.pow_le_pow_right (by decide) (Nat.le_of_not_lt h))
    simp [h, Nat.testBit_lt_two_pow lt]

end Entalith.Wasm
