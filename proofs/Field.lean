import review.Field
import library.LogTable

namespace Product

open Entalith Layout

def exp (i : Nat) := (Octets.atOffset segment i).val
def log (x : Nat) := exp (512+x)

set_option maxRecDepth 4096 in
theorem certified : LogTable.Laws exp log :=
  LogTable.sound (by decide +kernel)

theorem arithmetic : Arithmetic := by
  intro a b
  unfold byArray
  split
  · next h =>
    rw [← Polynomial.product_correct _ _ _ a.isLt]
    rcases h with rfl | rfl
    · exact (Polynomial.zero_left _ _).symm
    · exact (Polynomial.zero_right _ _).symm
  · next h =>
    exact certified.lookup a b (fun e => h (.inl e)) (fun e => h (.inr e))
      (index ((tables segment).log a) ((tables segment).log b)).isLt

theorem wrongPolynomial : ¬ FieldAt segment 0x11B :=
  fun h => (by decide +kernel : (byArray (tables segment) 128 2).val ≠
    Polynomial.remainder 0x11B 128 2) (h 128 2)

theorem changedTable : ¬ FieldAt (segment ^^^ 1) 0x11D :=
  fun h => (by decide +kernel : (byArray (tables (segment ^^^ 1)) 1 1).val ≠
    Polynomial.remainder 0x11D 1 1) (h 1 1)

end Product
