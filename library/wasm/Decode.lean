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

def localIndex (extra : Bool) : Grammar Local := do
  match ← byte with
  | 0 => pure .l0
  | 1 => pure .l1
  | 2 => if extra then pure .l2 else reject
  | _ => reject

private def word (p : Grammar Nat) : Grammar Word := do
  let x ← p
  if h : x < 2^32 then pure ⟨x,h⟩ else reject

/-- Two i32 arguments and at most one additional i32 local.
    A label, local index or alignment uses a single byte here. -/
def instruction (extra : Bool) (opcode : Nat) : Grammar Op := do
  match opcode with
  | 0x41 => return .const (← word readI32)
  | 0x20 => return .get (← localIndex extra)
  | 0x21 => return .set (← localIndex extra)
  | 0x22 => return .tee (← localIndex extra)
  | 0x71 => return .band
  | 0x6a => return .add
  | 0x73 => return .bxor
  | 0x45 => return .eqz
  | 0x0d => literal [0]; return .brIf
  | 0x2d => literal [0]; return .load8 (← word readU32)
  | 0x3a => literal [0]; return .store8 (← word readU32)
  | _ => reject

inductive Delimiter where
  | block | stop

/-- Consume a run of ordinary instructions and its delimiter. Every
    instruction consumes at least one byte, even with no immediate. -/
def sequence (extra : Bool) : Nat → Grammar (List Op × Delimiter)
  | 0 => reject
  | fuel+1 => do
    match ← byte with
    | 0x0b => return ([], .stop)
    | 0x02 => literal [0x40]; return ([], .block)
    | opcode =>
      let op ← instruction extra opcode
      let (rest, delim) ← sequence extra fuel
      return (op :: rest, delim)

def localVector : Grammar Bool := do
  match ← byte with
  | 0 => pure false
  | 1 => literal [1, 0x7f]; pure true
  | _ => reject

/-- A straight-line function has empty setup and body. Otherwise
    there is exactly one empty-typed block. No nested or later block
    may be mistaken for the end of the body or the function. -/
def expression (len : Nat) : Grammar Code := do
  let extra ← localVector
  let (first, delim) ← sequence extra len
  match delim with
  | .stop => return ⟨[], [], first⟩
  | .block =>
    let (body, .stop) ← sequence extra len | reject
    let (finish, .stop) ← sequence extra len | reject
    return ⟨first, body, finish⟩

end Entalith.Wasm
