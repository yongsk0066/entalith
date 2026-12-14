import review.Layout
import review.ProductImage
import library.Polynomial
import encoding.Octets

namespace Product

open Entalith Layout

/-- Absolute byte offset 135 follows the length of the active data vector. -/
def segment := Octets.drop image 135

def tables (data : Nat) : Tables where
  exp i := Octets.atOffset data i.val
  log x := Octets.atOffset data (512 + x.val)

def FieldAt (data modulus : Nat) : Prop :=
  ∀ a b : Byte, (byArray (tables data) a b).val = Polynomial.remainder modulus a.val b.val

def Arithmetic : Prop := FieldAt segment 0x11D

end Product
