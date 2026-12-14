import review.Product
import proofs.Field
import proofs.Layout

namespace Product

open Entalith Wasm Core

/-- The second compiler output resets the temporary a second time.
    Both exits and fallthrough reach the same state summary. -/
def multiply (reset : Bool) : List Op :=
  [.get .l0, .const 255, .band, .tee .l0, .eqz, .brIf] ++
  (if reset then [.const 0, .set .l2] else []) ++ [
    .get .l1, .const 255, .band, .tee .l1, .eqz, .brIf,
    .get .l0, .load8 1049088, .get .l1, .load8 1049088,
    .add, .load8 1048576, .set .l2]

def code : Code := ⟨[.const 0, .set .l2], multiply false, [.get .l2]⟩

def subject : Module := ⟨17, code, Layout.expBase, 768, segment⟩

def Decoded : Prop := decode image = some subject ∧ valid code = true ∧ LayoutOK subject
def Installed : Prop := ∃ m, instantiate subject = some m ∧ (calls code).applies m
def Executes : Prop := ∀ m : Memory, Layout.endAddress ≤ m.size → ∀ x y : Word,
  invoke code m 22 x y = .returned (widen (Layout.byAddress m.data (narrow x) (narrow y))) m

set_option maxRecDepth 4096 in
theorem decoded : Decoded := ⟨rfl, rfl, rfl, rfl, rfl⟩

def fresh : Memory := withSegment subject.pages subject.base subject.length subject.data

theorem installed : Installed := by
  have ok : instantiate subject = some fresh := rfl
  obtain ⟨size, _, contents⟩ := Wasm.installed ok
  refine ⟨fresh, ok, Nat.le_of_eq size.symm, ?_, ?_⟩
  · exact fun i => contents i.val (Nat.lt_trans i.isLt (by decide))
  · intro i
    have h : 512 + i.val < 768 := Nat.add_lt_add_left i.isLt 512
    exact (congrArg fresh.data (Nat.add_assoc Layout.expBase 512 i.val)).trans (contents _ h)

-- The standard general mask theorem uses choice in this Lean revision.
-- Prove the eight-bit specialization by bit extensionality.
theorem mask (x : Word) : band x 255 = widen (narrow x) := by
  apply Fin.ext
  change x.val &&& 255 = x.val % 2^8
  apply Nat.eq_of_testBit_eq
  intro i
  rw [Nat.testBit_and, Nat.testBit_mod_two_pow]
  by_cases h : i < 8
  · have on := Finite.of_below (p := Nat.testBit 255) (n := 8) (by decide) i h
    simp [h, on]
  · have lt : 255 < 2^i := Nat.lt_of_lt_of_le (by decide : 255 < 2^8)
      (Nat.pow_le_pow_right (by decide) (Nat.le_of_not_lt h))
    simp [h, Nat.testBit_lt_two_pow lt]

theorem sum (a b : Byte) : (add (widen a) (widen b)).val = a.val + b.val :=
  Nat.mod_eq_of_lt (Nat.lt_trans (Nat.add_lt_add a.isLt b.isLt) (by decide : 256+256 < 2^32))

theorem widen_val (b : Byte) : (widen b).val = b.val := rfl

def Joined : Prop := ∀ (m : Memory), Layout.endAddress ≤ m.size →
  ∀ (x y : Word) (reset : Bool) (reserve : Nat), ∃ (spare : Nat) (a b : Word),
    run true m (multiply reset) (reserve + if reset then 21 else 19) ⟨x,y,0,[]⟩ =
      .done (reserve + spare) m ⟨a,b,widen (Layout.byAddress m.data (narrow x) (narrow y)),[]⟩

theorem join (bounds : Layout.Fits) : Joined := by
  intro m size x y reset reserve
  obtain ⟨first, second, _, last, _⟩ := bounds m.data (narrow x) (narrow y)
  have first := Nat.lt_of_lt_of_le first size
  have second := Nat.lt_of_lt_of_le second size
  have last := Nat.lt_of_lt_of_le last size
  change 1049088 + (narrow x).val < m.size at first
  change 1049088 + (narrow y).val < m.size at second
  change 1048576 + ((m.data (1049088 + (narrow x).val)).val +
    (m.data (1049088 + (narrow y).val)).val) < m.size at last
  by_cases hx : narrow x = 0
  · refine ⟨if reset then 15 else 13, 0, y, ?_⟩
    cases reset <;>
      simp [multiply, run, step, Frame.read, Frame.write, mask, Layout.byAddress, hx, widen_val] <;> exact ⟨rfl,rfl⟩
  by_cases hy : narrow y = 0
  · refine ⟨7, widen (narrow x), 0, ?_⟩
    cases reset <;>
      simp [multiply, run, step, Frame.read, Frame.write, mask, Layout.byAddress, hx, hy, widen_val] <;> exact ⟨rfl,rfl⟩
  have logAddr : (1049088 : Word).val = 1049088 := rfl
  have expAddr : (1048576 : Word).val = 1048576 := rfl
  refine ⟨0, widen (narrow x), widen (narrow y), ?_⟩
  cases reset <;>
    simp [multiply, run, step, Frame.read, Frame.write, mask, sum, logAddr, expAddr,
      Layout.byAddress, hx, hy, widen_val, first, second, last] <;> rfl

theorem executes (bounds : Layout.Fits) : Executes := by
  intro m size x y
  obtain ⟨extra,a,b,h⟩ := join bounds m size x y false 1
  change enterBlock code m (1 + 19) ⟨x,y,0,[]⟩ = _
  change run true m code.body (1 + 19) ⟨x,y,0,[]⟩ = _ at h
  rw [enterBlock, h]
  cases extra <;> rfl

theorem contract (parsed : Decoded) (initial : Installed) (machine : Executes)
    (agreement : Layout.Preserves) (field : Arithmetic) : Contract := by
  obtain ⟨mem, start, allowed⟩ := initial
  refine ⟨subject, mem, parsed.1, parsed.2.1, parsed.2.2, start, allowed, ?_⟩
  intro m size intact x y
  refine ⟨_, machine m size x y, ?_⟩
  rw [widen_val, ← agreement _ _ intact]
  exact field (narrow x) (narrow y)

/-- Calls remain admissible across any prefix-preserving growth. -/
theorem extendsCall {c : Code} {before after : Memory} (ok : (calls c).applies before)
    (growth : after.Extends before) : (calls c).applies after := by
  refine ⟨Nat.le_trans ok.1 growth.1, ?_, ?_⟩
  · intro i
    have bound := Nat.lt_of_lt_of_le (Nat.add_lt_add_left i.isLt Layout.expBase)
      (by decide : Layout.expBase + 512 ≤ Layout.endAddress)
    exact (growth.2 _ (Nat.lt_of_lt_of_le bound ok.1)).trans (ok.2.1 i)
  · intro i
    have bound := Nat.lt_of_lt_of_le (Nat.add_lt_add_left i.isLt Layout.logBase)
      (by decide : Layout.logBase + 256 ≤ Layout.endAddress)
    exact (growth.2 _ (Nat.lt_of_lt_of_le bound ok.1)).trans (ok.2.2 i)

/-- A parseable module with the wrong initial layout cannot meet the contract,
    even if its instructions and arithmetic table are unchanged. -/
theorem wrongLayout {bytes : Nat} {m : Module} (parsed : decode bytes = some m)
    (wrong : ¬ LayoutOK m) : ¬ ContractFor bytes := by
  rintro ⟨actual, _, h, _, layout, _⟩
  have eq := Option.some.inj (h.symm.trans parsed)
  exact wrong (eq ▸ layout)

def corrupt : Memory :=
  {fresh with data := fun i => if i = 1048576 then 0 else fresh.data i}

theorem badPrestate :
    (calls code).domain corrupt ∧ ¬ (calls code).assumes corrupt ∧
    invoke code corrupt 22 1 1 = .returned 0 corrupt ∧ ¬ (calls code).guarantees corrupt := by
  have call : invoke code corrupt 22 1 1 = .returned 0 corrupt := rfl
  refine ⟨Nat.le_refl _, fun h => (by decide : (0 : Byte) ≠ 1) (h.1 0), call, ?_⟩
  intro all
  obtain ⟨value, result, expected⟩ := all 1 1
  rw [call] at result
  cases result
  exact (by decide : (0 : Nat) ≠ 1) expected

end Product
