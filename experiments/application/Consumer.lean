import experiments.application.Storage
import library.wasm.Contract

/- Execute a small downstream consumer over the measured columns. The
   writer is deliberately outside the execution claim. Its numbers remain
   the independently supplied inputs of the storage theorem. -/
namespace Application.Consumer
open Entalith Wasm Binary Observation Projection Storage Planes

structure Program where
  exportName : List Nat
  finish : List Op
  operation : Word → Word → Word

def Program.subject (p : Program) : Wasm.Module :=
  ⟨1, ⟨[], [], p.finish⟩, 0, 0, 1⟩

def Program.api (p : Program) : Interface :=
  ⟨p.exportName, fun mod _ => mod = p.subject, fun _ => True,
   fun before x y v after => v = p.operation x y ∧ after = before⟩

/-- Each step is the same function on every possible input memory.
    There are no shared-memory preconditions between these two modules. -/
structure Implements (p : Program) (image : Nat) : Prop where
  decoded : p.api.Decoded image p.subject
  repeated : p.api.Contract image (fun _ _ => True)
  calls : p.api.Calls p.subject.code

theorem program (p : Program) (image fuel : Nat)
    (parsed : p.api.Decoded image p.subject)
    (exec : ∀ m a b, invoke p.subject.code m fuel a b = .returned (p.operation a b) m) :
    Implements p image := by
  have calls : p.api.Calls p.subject.code :=
    Interface.verify parsed (fuel := fuel) fun m _ a b => ⟨_, _, exec m a b, ⟨rfl, rfl⟩, trivial⟩
  have frame : p.api.Stable (fun _ _ => True) := fun _ _ => trivial
  have start : p.api.Installed p.subject := ⟨withSegment 1 0 0 1, rfl, rfl, trivial⟩
  exact ⟨parsed, Interface.link parsed start (Interface.compose calls frame calls), calls⟩

def Run (p : Program) (m : Memory) (a b v : Word) :=
  ∃ fuel, Executes p.subject.code m a b fuel (.returned v m)

theorem Implements.exactly {p : Program} {image : Nat} (built : Implements p image)
    (m : Memory) (a b v : Word) : Run p m a b v ↔ v = p.operation a b := by
  obtain ⟨w, next, returned⟩ := built.calls m trivial a b
  obtain ⟨value, same⟩ := returned.2.1
  constructor
  · rintro ⟨_, execution⟩
    exact (Outcome.returned.inj (returned.forces execution)).1.trans value
  · intro eq
    rw [eq, ← value]
    subst next
    exact returned.1

def retain : Program :=
  ⟨[114,101,116,97,105,110], [.get .l0, .get .l1, .band], band⟩

def equal : Program :=
  ⟨[101,113,117,97,108], [.get .l0, .get .l1, .bxor, .eqz],
   fun x y => if (bxor x y).val = 0 then 1 else 0⟩

def retainImage : Nat :=
  0x10b7101200020000701090a00006e696174657206000279726f6d656d060213070100010305000102037f017f7f0260010701000000016d736100

def equalImage : Nat :=
  0x10b4573012000200008010a0a00006c6175716505000279726f6d656d060212070100010305000102037f017f7f0260010701000000016d736100

theorem maskBuilt : Implements retain retainImage :=
  program retain retainImage 3 rfl (by intros; rfl)

theorem testBuilt : Implements equal equalImage :=
  program equal equalImage 4 rfl (by intros; rfl)

def Accept (m n : Memory) (x mask expected : Word) : Prop :=
  ∃ recorded, Run retain m x mask recorded ∧ Run equal n recorded expected 1

/-- Composition across two distinct binaries. The argument of the second
    execution is the result of the first. Both leave their memories intact. -/
theorem accept_iff (m n : Memory) (x mask expected : Word) :
    Accept m n x mask expected ↔ band x mask = expected := by
  have iff (a b : Word) : (bxor a b).val = 0 ↔ a = b := by
    unfold bxor
    dsimp only
    rw [Nat.mod_eq_of_lt (Nat.xor_lt_two_pow a.isLt b.isLt), Fin.ext_iff]
    constructor
    · intro h
      have step := congrArg (fun k => k ^^^ b.val) h
      simp only [Nat.xor_assoc, Nat.xor_self, Nat.xor_zero, Nat.zero_xor] at step
      exact step
    · intro h
      rw [h, Nat.xor_self]
  unfold Accept
  simp only [maskBuilt.exactly, testBuilt.exactly, exists_eq_left]
  change ((1 : Word) = if (bxor (band x mask) expected).val = 0 then 1 else 0) ↔ _
  split
  · rename_i h
    exact ⟨fun _ => (iff _ _).mp h, fun _ => rfl⟩
  · rename_i h
    exact ⟨fun bad => False.elim ((by decide : (1 : Word) ≠ 0) bad),
           fun good => False.elim (h ((iff _ _).mpr good))⟩

def bit (b : Bool) : Word := if b then 1 else 0

private theorem literal (m n : Memory) (b f a : Bool) :
    Accept m n (bit b) (bit f) (bit a) ↔ (if f then b else false) = a := by
  rw [accept_iff]
  cases b <;> cases f <;> cases a <;> decide

def Selected (xs : Field) (target : Nat) (m n : Memory) (i : Nat) :=
  i < (2^xs.inputs) ∧ ∀ j : Fin xs.columns.length,
    Accept m n (bit (xs.columns[j].testBit i)) (bit (xs.mask.testBit j.val)) (bit (target.testBit j.val))

theorem selection (xs : Field) (target : Nat) (m n : Memory) :
    Selected xs target m n = Matches xs target := by
  funext i
  apply propext
  refine and_congr_right fun _ => ?_
  rw [funext_iff]
  apply forall_congr'
  intro j
  rw [literal]
  unfold measured atRow bits
  cases h : xs.mask.testBit j.val <;> simp [h]

def Result (xs : Field) (target answer : Nat) :=
  ∀ m n, Unique (Selected xs target m n) (output xs) (bits xs.width answer)

theorem recover (xs : Field) (target answer : Nat) (h : Storage.Result xs target answer) :
    Result xs target answer := by
  intro m n
  rw [selection]
  exact h

def Conflict (xs : Field) (target a b : Nat) :=
  ∀ m n, Selected xs target m n a ∧ Selected xs target m n b ∧ output xs a ≠ output xs b

theorem refute (xs : Field) (target a b : Nat) (h : Storage.Disagreement xs target a b) :
    Conflict xs target a b := by
  intro m n
  rw [selection]
  exact ⟨h.first, h.second, h.different⟩

end Application.Consumer
