import encoding.Grammar
import library.wasm.Typing

namespace Entalith.Wasm
open Octets Grammar

private def requireByteForm (ok : Bool) : Grammar Unit :=
  if ok then pure () else reject

/-- Grammar of u32 and s32 immediates. A continuation consumes one
    of five places. The high group of a five-byte encoding has four
    payload bits and, for s32, three copies of its sign. The result is
    the unsigned bit pattern, including sign extension modulo 2^32. -/
def groups (signed : Bool) : Nat → Grammar Nat
  | 0 => reject
  | fuel+1 => do
    let b ← byte
    if b < 128 then
      let last := if signed then b < 8 || b ≥ 120 else decide (b < 16)
      requireByteForm (fuel != 0 || last)
      pure (if signed && b ≥ 64 then 2^32 - 128 + b else b)
    else
      let hi ← groups signed fuel
      pure ((b - 128 + hi * 128) % (2^32))

def readU32 := groups false 5
def readI32 := groups true 5

def localIndex : Grammar Local := do
  match ← byte with
  | 0 => pure .l0
  | 1 => pure .l1
  | 2 => pure .l2
  | _ => reject

private def word (p : Grammar Nat) : Grammar Word := do
  let x ← p
  if h : x < 2^32 then pure ⟨x,h⟩ else reject

/-- One unshared memory, natural byte alignment, three i32 locals.
    A label, local index or alignment uses a single byte here. -/
def instruction (opcode : Nat) : Grammar Op := do
  match opcode with
  | 0x41 => return .const (← word readI32)
  | 0x20 => return .get (← localIndex)
  | 0x21 => return .set (← localIndex)
  | 0x22 => return .tee (← localIndex)
  | 0x71 => return .band
  | 0x6a => return .add
  | 0x73 => return .bxor
  | 0x45 => return .eqz
  | 0x0d => literal [0]; return .brIf
  | 0x2d => literal [0]; return .load8 (← word readU32)
  | 0x3a => literal [0]; return .store8 (← word readU32)
  | _ => reject

/-- Body length bounds the number of opcodes including the terminator.
    Every command consumes at least its opcode, even with no immediate. -/
def sequence (stop : Nat) : Nat → Grammar (List Op)
  | 0 => reject
  | fuel+1 => do
    let opcode ← byte
    if opcode = stop then return []
    let op ← instruction opcode
    return op :: (← sequence stop fuel)

/-- A single empty-typed block between two instruction lists. Stack
    validation is a separate pass over the resulting syntax tree. -/
def expression (len : Nat) : Grammar Code := do
  let setup ← sequence 0x02 len
  literal [0x40]
  let body ← sequence 0x0b len
  let finish ← sequence 0x0b len
  return ⟨setup, body, finish⟩

end Entalith.Wasm
