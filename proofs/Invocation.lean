import review.Invocation
import proofs.Product

namespace FieldABI
open Entalith Wasm

theorem put {m : Memory} (ready : Ready m) (i : Nat) (v : Byte)
    (apart : i < Layout.expBase ∨ cell ≤ i) : Ready (m.put i v) := by
  refine ⟨ready.1,⟨?_,?_⟩,ready.2.2⟩
  · intro k
    have lt := k.isLt
    have ne : Layout.expBase + k.val ≠ i := by
      unfold cell Layout.expBase at *
      omega
    exact (ite_eq_right ne).trans (ready.2.1.1 k)
  · intro k
    have lt := k.isLt
    have ne : Layout.logBase + k.val ≠ i := by
      unfold cell Layout.logBase Layout.expBase at *
      omega
    exact (ite_eq_right ne).trans (ready.2.1.2 k)

theorem stable {m next : Memory} (ready : Ready m) (host : Host m next) : Ready next := by
  induction host with
  | extend growth pages =>
    have ok := Product.extendsCall (c := Product.code) ⟨ready.1,ready.2.1⟩ growth
    exact ⟨ok.1,ok.2,pages⟩
  | write i v _ apart => exact put ready i v apart
  | recheck eq table =>
    obtain ⟨p,limit,h⟩ := ready.2.2
    exact ⟨Nat.le_trans ready.1 (Nat.le_of_eq eq),table,p,limit,eq.symm.trans h⟩
  | seq _ _ first second => exact second (first ready)

theorem fresh : Ready Product.fresh := by
  obtain ⟨m,h,ok⟩ := Product.installed
  have eq : m = Product.fresh := Option.some.inj
    (h.symm.trans (show instantiate Product.subject = some Product.fresh from rfl))
  subst m
  exact ⟨ok.1,ok.2,17,by decide,rfl⟩

theorem fieldResult (agreement : Layout.Preserves) (field : Product.Arithmetic)
    {m : Memory} (intact : Intact m) (x y : Word) :
    (Layout.byAddress m.data (narrow x) (narrow y)).val = value x y := by
  rw [← agreement _ _ intact]
  exact field (narrow x) (narrow y)

end FieldABI

namespace Product
open Entalith Wasm FieldABI

def budget : Nat := 22
def Parsed : Prop := api.Decoded image subject
def Start : Prop := api.Installed subject
def Execution : Prop := api.Condition subject.code budget
def OneCall : Prop := api.Calls subject.code
def Stable : Prop := api.Stable FieldABI.Host
def TwoCalls : Prop := api.Pair subject.code FieldABI.Host

theorem parsed : Parsed := decoded.1
theorem start : Start := ⟨fresh,rfl,⟨decoded.2.2,rfl⟩,FieldABI.fresh⟩
theorem frame : Stable := fun ok host => FieldABI.stable ok host
theorem execution (run : Executes) (agreement : Layout.Preserves) (field : Arithmetic) :
    Execution := by
  intro m ok x y
  exact ⟨_,_,run m ok.1 x y,⟨fieldResult agreement field ok.2.1 x y,rfl⟩,ok⟩

end Product

namespace Accumulator
open Entalith Wasm FieldABI

def code : Code where
  setup := [.const 0, .set .l2]
  body := Product.multiply true
  finish := [.const 0, .const 0, .load8 1049344, .get .l2, .bxor, .tee .l2,
    .store8 1049344, .get .l2, .const 255, .band]

def subject : Module := ⟨17, code, Layout.expBase, 768, Product.segment⟩
def budget : Nat := 33
def Parsed : Prop := api.Decoded image subject
def Start : Prop := api.Installed subject
def Execution : Prop := api.Condition subject.code budget
def OneCall : Prop := api.Calls subject.code
def Stable : Prop := api.Stable FieldABI.Host
def TwoCalls : Prop := api.Pair subject.code FieldABI.Host

set_option maxRecDepth 4096 in
theorem parsed : Parsed := rfl
theorem start : Start := ⟨Product.fresh,rfl,⟨⟨rfl,rfl,rfl⟩,rfl⟩,FieldABI.fresh⟩
theorem frame : Stable := fun ok host => FieldABI.stable ok host

def update (a b : Byte) : Byte :=
  ⟨a.val ^^^ b.val, Nat.xor_lt_two_pow (n := 8) a.isLt b.isLt⟩

theorem xorByte (a b : Byte) : bxor (widen a) (widen b) = widen (update a b) := by
  apply Fin.ext
  exact Nat.mod_eq_of_lt (Nat.lt_trans (update a b).isLt (by decide : 256 < 2^32))

theorem low (a : Byte) : narrow (widen a) = a := Fin.ext (Nat.mod_eq_of_lt a.isLt)

theorem commit (m : Memory) (size : Layout.endAddress ≤ m.size)
    (extra : Nat) (a b : Word) (p : Byte) :
    finishCall code m (10 + extra) ⟨a,b,widen p,[]⟩ =
      .returned (widen (update (m.data cell) p)) (m.put cell (update (m.data cell) p)) := by
  have addr : (1049344 : Word).val = cell := rfl
  have inside := Nat.lt_of_lt_of_le (by decide : cell < Layout.endAddress) size
  rw [Nat.add_comm]
  simp [finishCall, code, run, step, Frame.read, Frame.write, addr, inside,
    Product.mask, xorByte, low]

theorem execution (joined : Product.Joined) (agreement : Layout.Preserves)
    (field : Product.Arithmetic) : Execution := by
  intro m ok x y
  let p := Layout.byAddress m.data (narrow x) (narrow y)
  let v := update (m.data cell) p
  have result := fieldResult agreement field ok.2.1 x y
  refine ⟨widen v,m.put cell v,?_,⟨?_,?_⟩,put ok cell v (.inr (Nat.le_refl _))⟩
  · obtain ⟨extra,a,b,h⟩ := joined m ok.1 x y true 10
    change enterBlock code m (10 + 21) ⟨x,y,0,[]⟩ = _
    change run true m code.body (10 + 21) ⟨x,y,0,[]⟩ = _ at h
    rw [enterBlock, h]
    exact commit m ok.1 extra a b p
  · rw [← result]; rfl
  · rw [low]

end Accumulator
