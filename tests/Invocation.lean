import proofs.Invocation
import library.wasm.Resume

namespace InvocationControls
open Entalith Wasm FieldABI

set_option maxRecDepth 4096

/-- Assemble the same two instantiations without traversing a plan. -/
theorem product : Product.Repeated :=
  Interface.link (s := Product.api) (mod := Product.subject) Product.parsed Product.start
    (Interface.compose (mod := Product.subject)
      (Interface.verify Product.parsed (Product.execution (Product.executes Layout.fits)
        Layout.preserves Product.arithmetic)) Product.frame
      (Interface.verify Product.parsed (Product.execution (Product.executes Layout.fits)
        Layout.preserves Product.arithmetic)))

theorem accumulate : Accumulator.Repeated :=
  Interface.link (s := Accumulator.api) (mod := Accumulator.subject)
    Accumulator.parsed Accumulator.start
    (Interface.compose (mod := Accumulator.subject)
      (Interface.verify Accumulator.parsed (Accumulator.execution (Product.join Layout.fits)
        Layout.preserves Product.arithmetic)) Accumulator.frame
      (Interface.verify Accumulator.parsed (Accumulator.execution (Product.join Layout.fits)
        Layout.preserves Product.arithmetic)))

def fresh := Product.fresh
def changed := fresh.put cell 29
def grown : Memory := {changed with size := 18 * 65536}
def adjacent := grown.put (cell+1) 77
def broken := adjacent.put Layout.expBase 0
def repaired := broken.put Layout.expBase 1

theorem allowed : Host changed adjacent :=
  .seq (.extend (next := grown) ⟨by decide,fun _ _ => rfl⟩ ⟨18,by decide,rfl⟩)
    (.write _ _ (by decide) (.inr (by decide)))

example : invoke Accumulator.code fresh 33 128 2 = .returned 29 changed := rfl
example : invoke Accumulator.code changed 33 1 1 = .returned 28 (changed.put cell 28) := rfl
example : invoke Accumulator.code adjacent 33 1 1 = .returned 28 (adjacent.put cell 28) := rfl
example : invoke Accumulator.code repaired 33 1 1 = .returned 28 (repaired.put cell 28) := rfl
example : invoke Accumulator.code fresh 32 1 1 = .exhausted := rfl

theorem counterexample :
    Ready adjacent ∧ ¬ Host adjacent broken ∧
    invoke Accumulator.code broken 33 1 1 = .returned 29 (broken.put cell 29) ∧
    ¬ Accumulator.api.post broken 1 1 29 (broken.put cell 29) := by
  have ok : Ready adjacent := stable (put FieldABI.fresh cell 29 (.inr (Nat.le_refl _))) allowed
  refine ⟨ok,fun host => ?_,rfl,fun post => ?_⟩
  · exact (by decide : (0 : Byte) ≠ 1) ((stable ok host).2.1.1 0)
  · exact (by decide : (29 : Nat) ≠ 28) post.1

-- No false rollback of writes that precede a genuine trap.
def beforeFault : Code := ⟨[.get .l0,.get .l1,.store8 0],[],[.get .l0,.load8 1]⟩
def onePage := withSegment 1 0 0 1
example : valid beforeFault = true := rfl
example : invoke beforeFault onePage 5 65535 259 = .trap (onePage.put 65535 3) := rfl
example : invoke beforeFault onePage 4 65535 259 = .exhausted := rfl
example : invoke beforeFault onePage 5 65536 259 = .trap onePage := rfl
example : invoke beforeFault onePage 5 0 259 = .returned 0 (onePage.put 0 3) := rfl
example : step fresh ⟨0,0,0,[0,0xffffffff]⟩ (.store8 1) = .trap := rfl
example : step fresh ⟨0,0,0,[0]⟩ (.store8 1) = .invalid := rfl
example : valid ⟨[],[.const 1,.const 1,.brIf,.set .l0],[.const 1]⟩ = false := rfl

-- The grammar accepts an alternative constant but the old return no longer holds.
def one := Product.image ^^^ (1 <<< (8*63))
def modified := {Product.subject with code := {Product.code with setup := [.const 1,.set .l2]}}
example : Product.decode one = some modified := rfl
example : invoke modified.code fresh 22 0 0 = .returned 1 fresh := rfl
example : decodeModule Accumulator.api.name Product.image = none := rfl
example : decodeModule Product.api.name Accumulator.image = none := rfl
example : decodeModule Accumulator.api.name (Accumulator.image ^^^ (1 <<< (8*143))) = none := rfl
example : decodeModule Accumulator.api.name (Accumulator.image ^^^ (1 <<< (8*142))) = none := rfl
example : allowedName [109,101,109,111,114,121] = false := rfl

end InvocationControls
