import Entalith.Core.Claim
import review.Field
import library.wasm.Module

namespace Product
open Entalith Wasm Core

def decode := decodeModule [112, 114, 111, 100, 117, 99, 116] -- product

/-- Pin the initial layout independently of the decoder. Later calls can use
    larger memories if the indexed table is intact at the original addresses. -/
def LayoutOK (m : Module) : Prop :=
  m.pages = 17 ∧ m.base = Layout.expBase ∧ m.length = 768

def calls (code : Code) : Claim Memory where
  domain m := Layout.endAddress ≤ m.size
  assumes m := Layout.intact (tables segment) m.data
  guarantees m := ∀ x y : Word, ∃ value : Word,
    invoke code m 22 x y = .returned value m ∧
    value.val = Polynomial.remainder 0x11D (x.val % 256) (y.val % 256)

/-- The decoder, instantiation and every permitted invocation refer to the
    same module. The arithmetic specification uses the low byte of each i32. -/
def ContractFor (bytes : Nat) : Prop := ∃ mod initial,
  decode bytes = some mod ∧ valid mod.code = true ∧ LayoutOK mod ∧
  instantiate mod = some initial ∧ (calls mod.code).applies initial ∧ Holds (calls mod.code)

def Contract : Prop := ContractFor image

end Product
