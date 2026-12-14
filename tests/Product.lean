import proofs.Product

/- Ground controls for the exact byte boundary and execution distinctions. -/
namespace Product.Controls
open Entalith Wasm
set_option maxRecDepth 4096

-- Packing uses the same range check as the artifact comparison.
example : Octets.encode [] = some 1 := rfl
example : Octets.encode [1, 0] = some 65537 := rfl
example : Octets.encode [1] = some 257 := rfl
example : Octets.encode [256] = none := rfl
example : Octets.encode [0, 256, 0] = none := rfl

example : decode (image ^^^ 1) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 48))) = none := rfl  -- export name
example : decode (image ^^^ (1 <<< (8 * 58))) = none := rfl  -- body length
example : decode (image ^^^ (1 <<< (8 * 62))) = none := rfl  -- unsupported opcode
example : decode (image ^^^ (1 <<< (8 * 78))) = none := rfl  -- branch depth
example : decode (image ^^^ (1 <<< (8 * 134))) = none := rfl -- data length
example : decode (image + (255 <<< (8*903))) = none := rfl    -- trailing zero

-- Each section size, then the nested body and vector lengths.
example : decode (image ^^^ (1 <<< (8 * 9))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 18))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 22))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 29))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 34))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 56))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 123))) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 133))) = none := rfl

-- Both edits remain valid modules. Follow the decoded metadata through
-- instantiation to distinguish a changed result from a changed initial size.
def shifted := image ^^^ (1 <<< (8 * 128))
def larger := image ^^^ (3 <<< (8 * 32))
def moved : Module := {subject with base := 1048577}
def more : Module := {subject with pages := 18}

theorem movedData : decode shifted = some moved := rfl
theorem morePages : decode larger = some more := rfl
example : ¬ ContractFor shifted := wrongLayout movedData (fun h =>
  (by decide : (1048577 : Nat) ≠ Layout.expBase) h.2.1)
example : ¬ ContractFor larger := wrongLayout morePages (fun h =>
  (by decide : (18 : Nat) ≠ 17) h.1)
example : ∃ m, instantiate moved = some m ∧ m.size = 17 * 65536 ∧
    m.data 1048576 = 0 ∧ m.data 1048577 = 1 ∧ invoke moved.code m 22 2 2 = .returned 0 m :=
  ⟨withSegment 17 1048577 768 segment, rfl, rfl, rfl, rfl, rfl⟩
example : ∃ m, instantiate more = some m ∧ m.size = 18 * 65536 ∧
    invoke more.code m 22 2 2 = .returned 4 m :=
  ⟨withSegment 18 1048576 768 segment, rfl, rfl, rfl⟩
example : (calls code).applies {fresh with size := 18 * 65536} := by
  apply extendsCall (before := fresh)
  · obtain ⟨m, h, ok⟩ := Product.installed
    have eq : fresh = m := Option.some.inj ((show instantiate subject = some fresh from rfl).symm.trans h)
    exact eq.symm ▸ ok
  · exact ⟨by decide, fun _ _ => rfl⟩

-- A changed table can still decode and validate.
example : decode (image ^^^ (1 <<< (8 * 135))) = some {subject with data := segment ^^^ 1} := rfl
example : ¬ FieldAt (segment ^^^ 1) 0x11D := changedTable
example : ¬ FieldAt segment 0x11B := wrongPolynomial

-- The same bits can denote different signed and unsigned immediates.
example : readI32.read (Octets.pack [0x7f]) = some (0xffffffff, 1) := rfl
example : readU32.read (Octets.pack [0x7f]) = some (127, 1) := rfl
example : readI32.read (Octets.pack [0x80, 0x80, 0x80, 0x80, 0x78]) = some (0x80000000, 1) := rfl
example : readI32.read (Octets.pack [0xff, 0xff, 0xff, 0xff, 0x07]) = some (0x7fffffff, 1) := rfl
example : readI32.read (Octets.pack [0x80, 0x80, 0x80, 0x80, 0x08]) = none := rfl
example : readI32.read (Octets.pack [0xff, 0xff, 0xff, 0xff, 0x77]) = none := rfl
example : readU32.read (Octets.pack [0xff, 0xff, 0xff, 0xff, 0x0f]) = some (0xffffffff, 1) := rfl
example : readU32.read (Octets.pack [0x80]) = none := rfl

example : (instruction true 0x2d).read (Octets.pack [0, 128, 128, 128, 128, 16]) = none := rfl
example : (instruction true 0x2d).read (Octets.pack [0, 128, 128, 128, 128, 128, 0]) = none := rfl
example : (instruction true 0x20).read (Octets.pack [3]) = none := rfl
example : (instruction true 0x36).read (Octets.pack [0, 0]) = none := rfl
example : valid {code with body := [.add]} = false := rfl
example : valid {code with setup := [.const 0, .brIf]} = false := rfl
example : valid {code with finish := []} = false := rfl
example : init 16 1048576 768 segment = none := rfl
example : invoke code fresh 21 1 1 = .exhausted := rfl
example : invoke code fresh 9 256 1 = .returned 0 fresh := rfl
example : invoke code fresh 15 1 256 = .returned 0 fresh := rfl
example : invoke code ⟨0, fresh.data⟩ 22 1 1 = .trap ⟨0, fresh.data⟩ := rfl
example : invoke code fresh 22 0xFFFFFF80 0xFFFF0102 = .returned 0x1D fresh := rfl
example : add 0xffffffff 1 = 0 := rfl
example : step fresh ⟨0, 0, 0, [0xffffffff]⟩ (.load8 1) = .trap := rfl

end Product.Controls
