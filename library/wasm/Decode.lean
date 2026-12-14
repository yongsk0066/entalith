import library.wasm.Machine

namespace Entalith.Wasm

open Octets

/-- Up to five base-128 groups. The fifth has only four payload bits.
    Redundant zero or sign groups are legal, including the load offsets in
    the measured binary. Return a 32-bit pattern even for a signed immediate. -/
private def groups (signed : Bool) : Nat → Nat → Option (Nat × Nat)
  | 0, _ => none
  | fuel+1, input => do
    let (b, tail) ← octet input
    if b < 128 then
      if fuel = 0 then
        guard (if signed then b < 8 || b ≥ 120 else b < 16)
      let value := if signed && b ≥ 64 then 2^32 - 128 + b else b
      return (value, tail)
    let (hi, rest) ← groups signed fuel tail
    return ((b - 128 + hi * 128) % (2^32), rest)

def readU32 := groups false 5
def readI32 := groups true 5

def localIndex (input : Nat) : Option (Local × Nat) := do
  match ← octet input with
  | (0, rest) => return (.l0, rest)
  | (1, rest) => return (.l1, rest)
  | (2, rest) => return (.l2, rest)
  | _ => none

/-- Only the constants 0 and 255 are in this instruction alphabet. -/
def decodeOp (opcode input : Nat) : Option (Op × Nat) := do
  match opcode with
  | 0x41 =>
    match ← readI32 input with
    | (0, rest) => return (.const 0, rest)
    | (255, rest) => return (.const 255, rest)
    | _ => none
  | 0x20 =>
    let (i, rest) ← localIndex input
    return (.get i, rest)
  | 0x21 =>
    let (i, rest) ← localIndex input
    return (.set i, rest)
  | 0x22 =>
    let (i, rest) ← localIndex input
    return (.tee i, rest)
  | 0x71 => return (.band, input)
  | 0x6a => return (.add, input)
  | 0x45 => return (.eqz, input)
  | 0x0d => return (.brIf, ← strip input [0])
  | 0x2d =>
    let (offset, rest) ← readU32 (← strip input [0])
    if h : offset < 2^32 then return (.load8 ⟨offset, h⟩, rest)
    none
  | _ => none

def sequence (stop : Nat) : Nat → Nat → Option (List Op × Nat)
  | 0, _ => none
  | fuel+1, input => do
    let (op, tail) ← octet input
    if op = stop then return ([], tail)
    let (instruction, rest) ← decodeOp op tail
    let (ops, endPos) ← sequence stop fuel rest
    return (instruction :: ops, endPos)

/-- One block with no parameters or results, delimited by block, end and end.
    Leave the tail after the function end for the enclosing size check. -/
def decodeCode (len bytes : Nat) : Option (Code × Nat) := do
  let (setup, pre) ← sequence 0x02 len bytes
  let (body, post) ← sequence 0x0b len (← strip pre [0x40])
  let (finish, rest) ← sequence 0x0b len post
  let code := Code.mk setup body finish
  guard (valid code)
  return (code, rest)

end Entalith.Wasm
