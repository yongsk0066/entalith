import library.wasm.Machine

namespace Entalith.Wasm

open Octets

def octet (input : Nat) : Option (Nat × Nat) :=
  if input ≥ 256 then some (input % 256, input >>> 8) else none

/-- The actual offsets include redundant zero groups. A u32 uses at most five
    groups and must still fit after the groups have been joined. -/
def unsigned : Nat → Nat → Option (Nat × Nat)
  | 0, _ => none
  | fuel+1, input => do
    let (b, tail) ← octet input
    if b < 128 then return (b, tail)
    let (hi, rest) ← unsigned fuel tail
    return (b - 128 + hi * 128, rest)

def localIndex (input : Nat) : Option (Local × Nat) := do
  match ← octet input with
  | (0, rest) => return (.l0, rest)
  | (1, rest) => return (.l1, rest)
  | (2, rest) => return (.l2, rest)
  | _ => none

/-- Only signed LEB encodings of 0 and 255 are in this instruction alphabet. -/
def decodeOp (opcode input : Nat) : Option (Op × Nat) := do
  match opcode with
  | 0x41 =>
    match ← octet input with
    | (0, rest) => return (.const 0, rest)
    | (0xff, rest) => return (.const 255, ← strip rest [1])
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
    let (offset, rest) ← unsigned 5 (← strip input [0])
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
    Length agreement includes the function end. -/
def decodeCode (len bytes : Nat) : Option Code := do
  let (setup, pre) ← sequence 0x02 len bytes
  let (body, post) ← sequence 0x0b len (← strip pre [0x40])
  let (finish, rest) ← sequence 0x0b len post
  guard (rest == drop bytes len)
  let code := Code.mk setup body finish
  guard (valid code)
  return code

end Entalith.Wasm
