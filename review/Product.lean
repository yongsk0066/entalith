import Entalith.Core.Claim
import review.Field
import library.wasm.Decode

namespace Product

open Entalith Wasm Core

/-- A singleton module shape. Fixed sections also exclude imports, start, extra
    functions, globals and custom sections. Code and data are decoded separately. -/
structure Module where
  code : Code
  data : Nat

def decode (bytes : Nat) : Option Module := do
  let input ← Octets.strip bytes [
    0, 0x61, 0x73, 0x6d, 1, 0, 0, 0,       -- Wasm v1
    1, 7, 1, 0x60, 2, 0x7f, 0x7f, 1, 0x7f, -- (i32, i32) → i32
    3, 2, 1, 0,                            -- function 0 has type 0
    4, 5, 1, 0x70, 1, 1, 1,                -- unused funcref table, min = max = 1
    5, 3, 1, 0, 17,                        -- memory 0, 17 unshared pages
    7, 20, 2,                              -- two exports
    6, 109, 101, 109, 111, 114, 121, 2, 0, -- memory
    7, 112, 114, 111, 100, 117, 99, 116, 0, 0, -- product
    10, 65, 1, 63, 1, 1, 0x7f]            -- one body, one extra i32 local
  let code ← decodeCode 60 input
  let data ← Octets.strip (Octets.drop input 60) [
    11, 0x8a, 6, 1, 0,                      -- 778-byte section, one active segment
    0x41, 0x80, 0x80, 0xc0, 0, 0x0b,       -- i32.const 1048576, end
    0x80, 6]                                -- 768 bytes
  guard (Octets.sized data 768)
  return ⟨code, data⟩

def instantiate (mod : Module) : Option Memory :=
  init 17 1048576 768 mod.data

def calls (code : Code) : Claim Memory where
  domain m := m.size = 17 * 65536
  assumes m := Layout.intact (tables segment) m.data
  guarantees m := ∀ x y : Word, ∃ value : Word,
    invoke code m 22 x y = .returned value m ∧
    value.val = Polynomial.remainder 0x11D (x.val % 256) (y.val % 256)

/-- Connect the reviewer-owned bytes to a real initial state and to every allowed
    later call, including inputs with high bits set. -/
def Contract : Prop := ∃ mod initial,
  decode image = some mod ∧ valid mod.code = true ∧
  instantiate mod = some initial ∧ (calls mod.code).applies initial ∧ Holds (calls mod.code)

end Product
