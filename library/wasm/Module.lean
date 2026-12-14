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

open Grammar

def framed {α : Type} (part : Nat → Grammar α) : Grammar α := do
  let size ← readU32
  lengthIs size (part size)

def sectionOf {α : Type} (id : Nat) (contents : Grammar α) : Grammar α := do
  literal [id]
  framed (fun _ => contents)

/-- Only printable nonempty ASCII export names disjoint from "memory".
    The calling convention is always (i32, i32) → i32. -/
def allowedName (name : List Nat) : Bool :=
  !name.isEmpty && name != [109,101,109,111,114,121] && name.all (fun b => 32 ≤ b && b < 127)

/-- The relational interpretation of this grammar uses concatenation,
    exact lengths and terminal bytes. It never calls the packed decoder.
    Fixed vectors have one accepted spelling. Numeric immediates, names,
    section sizes, body size and segment fields have their own grammars. -/
def binary (name : List Nat) : Grammar Module := do
  if !allowedName name then reject else pure ()
  literal [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0]
  sectionOf 1 (literal [1, 0x60, 2, 0x7f, 0x7f, 1, 0x7f])
  sectionOf 3 (literal [1, 0])
  sectionOf 4 (literal [1, 0x70, 1, 1, 1])
  let pages ← sectionOf 5 do
    literal [1, 0]
    let n ← readU32
    if n ≤ 65536 then pure n else reject
  sectionOf 7 do
    literal [2, 6, 109, 101, 109, 111, 114, 121, 2, 0]
    let size ← readU32
    lengthIs size (literal name)
    literal [0, 0]
  let code ← sectionOf 10 do
    literal [1]
    framed fun size => do
      literal [1, 1, 0x7f]
      expression size
  sectionOf 11 do
    literal [1, 0, 0x41]
    let base ← readI32
    literal [0x0b]
    let len ← readU32
    let data ← payload len
    return ⟨pages,code,base,len,data⟩

def decodeModule (name : List Nat) (bytes : Nat) : Option Module := do
  let m ← (binary name).parse bytes
  if valid m.code then return m else none

/-- A relational specification independent of the packed cursor and
    of the executable stack checker. -/
def Describes (name xs : List Nat) (m : Module) : Prop :=
  (binary name).accepts m xs ∧ WellTyped m.code

theorem decoded_iff (name : List Nat) (src : Nat) (m : Module) :
    decodeModule name src = some m ↔
      ∃ xs, Octets.encode xs = some src ∧ Describes name xs m := by
  constructor
  · intro h
    obtain ⟨actual,hdec,hvalid⟩ := Option.bind_eq_some_iff.mp h
    change (if valid actual.code then some actual else none) = some m at hvalid
    split at hvalid
    · have hm := Option.some.inj hvalid
      subst actual
      obtain ⟨xs,enc,ok⟩ := ((binary name).recognized src m).mp hdec
      exact ⟨xs,enc,ok,(checked_iff m.code).mp (by assumption)⟩
    · contradiction
  · rintro ⟨xs,enc,syntaxOk,typing⟩
    exact Option.bind_eq_some_iff.mpr ⟨m, ((binary name).correspondence enc m).mpr syntaxOk,
      by simp [(checked_iff m.code).mpr typing]⟩

theorem decoder_correspondence (name : List Nat) {xs : List Nat} {src : Nat}
    (enc : Octets.encode xs = some src) (m : Module) :
    decodeModule name src = some m ↔ Describes name xs m := by
  rw [decoded_iff]
  constructor
  · rintro ⟨ys,enc',h⟩
    exact encode_injective enc' enc ▸ h
  · exact fun h => ⟨xs, enc, h⟩

end Entalith.Wasm
