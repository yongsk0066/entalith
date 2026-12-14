import library.wasm.Decode

namespace Entalith.Wasm
open Octets

/-- The supported shape has one binary i32 function, one unshared memory
    without a maximum and one active segment. No imports or start function. -/
structure Module where
  pages : Nat
  code : Code
  base : Nat
  length : Nat
  data : Nat

def instantiate (m : Module) : Option Memory :=
  init m.pages m.base m.length m.data

/-- The initial allocation and every installed byte agree with the decoded
    memory and segment, independently of which code uses them. -/
theorem installed {m : Module} {mem : Memory} (ok : instantiate m = some mem) :
    mem.size = m.pages * 65536 ∧ m.base + m.length ≤ mem.size ∧
    ∀ i, i < m.length → mem.data (m.base + i) = atOffset m.data i := by
  unfold instantiate init at ok
  split at ok
  · rename_i h
    cases ok
    obtain ⟨pair, _⟩ := Bool.and_eq_true_iff.mp h
    refine ⟨rfl, of_decide_eq_true (Bool.and_eq_true_iff.mp pair).2, ?_⟩
    intro i bound
    simp [withSegment, Nat.add_sub_cancel_left, Nat.le_add_right, bound]
  · contradiction

/-- A successful parser must leave the exact suffix indicated by the size.
    In an encoded stream the final marker makes distinct suffix lengths distinct.
    Each nested size (including the function body) is checked independently. -/
private def framed {α : Type} (read : Nat → Nat → Option (α × Nat))
    (input : Nat) : Option (α × Nat) := do
  let (len, bytes) ← readU32 input
  let (value, rest) ← read len bytes
  guard (rest != 0 && rest == drop bytes len)
  return (value, rest)

private def readSection {α : Type} (id : Nat) (read : Nat → Option (α × Nat))
    (input : Nat) : Option (α × Nat) := do
  framed (fun _ => read) (← strip input [id])

private def fixed (id : Nat) (fields : List Nat) (input : Nat) : Option Nat := do
  let (_, rest) ← readSection id (fun bytes => do return ((), ← strip bytes fields)) input
  return rest

private def readMemory (input : Nat) : Option (Nat × Nat) := do
  let (pages, tail) ← readU32 (← strip input [1, 0])
  guard (pages ≤ 65536)
  return (pages, tail)

private def readExport (name : List Nat) (input : Nat) : Option (Unit × Nat) := do
  let bytes ← strip input [2, 6, 109, 101, 109, 111, 114, 121, 2, 0] -- memory 0
  let (n, tail) ← readU32 bytes
  guard (n == name.length)
  return ((), ← strip (← strip tail name) [0, 0]) -- function 0

private def readFunction (input : Nat) : Option (Code × Nat) := do
  let body ← strip input [1]
  framed (fun len bytes => do
    decodeCode len (← strip bytes [1, 1, 0x7f])) body -- one extra i32 local

private def readData (input : Nat) : Option ((Nat × Nat × Nat) × Nat) := do
  let (base, expr) ← readI32 (← strip input [1, 0, 0x41])
  let (len, data) ← readU32 (← strip expr [0x0b])
  -- Only the last section can contain data. Keep the vector's marker.
  guard (sized data len)
  return ((base, len, data), drop data len)

/-- Recognize a deliberately small module language. Exact tags and type
    bytes select one form. Sizes, layout and the instruction stream come
    from the file. Unsupported encodings can fail even for a valid module. -/
def decodeModule (name : List Nat) (bytes : Nat) : Option Module := do
  let header ← strip bytes [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0]
  let types ← fixed 1 [1, 0x60, 2, 0x7f, 0x7f, 1, 0x7f] header
  let funcs ← fixed 3 [1, 0] types
  let tables ← fixed 4 [1, 0x70, 1, 1, 1] funcs
  let (pages, memory) ← readSection 5 readMemory tables
  let (_, exports) ← readSection 7 (readExport name) memory
  let (code, body) ← readSection 10 readFunction exports
  let ((base, len, data), rest) ← readSection 11 readData body
  guard (rest == 1)
  return ⟨pages, code, base, len, data⟩

end Entalith.Wasm
