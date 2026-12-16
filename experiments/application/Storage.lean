import experiments.application.Translation
import experiments.application.Planes

/- Transpose the measured table so column j contains bit j of every
   return in input order. No algebraic structure is required of the table. -/
namespace Application.Storage
open Entalith Binary Observation Projection Planes

structure Field where
  inputs : Nat
  shift : Nat
  width : Nat
  mask : Nat
  columns : List Nat

def measured (xs : Field) : Columns xs.columns.length :=
  fun j => if xs.mask.testBit j.val then xs.columns[j] else 0

def output (xs : Field) (i : Nat) : Vec xs.width := bits _ (i >>> xs.shift)

def Matches (xs : Field) (retained i : Nat) : Prop :=
  i < (2^xs.inputs) ∧ atRow (measured xs) i = bits xs.columns.length retained

def observed (xs : Field) (retained : Nat) : Nat :=
  select (2^xs.inputs) (measured xs) (bits _ retained)

def allowed (xs : Field) (b : Branch) : Nat :=
  let s := b.source.system
  select (2^xs.inputs) (multiply s.a (inputs b.source.inputs)) s.b

def readings (xs : Field) (b : Branch) : Columns b.view.rows.length :=
  transform (2^xs.inputs) b.view (transform (2^xs.inputs) b.source.project (inputs b.source.inputs))

def check (xs : Field) (retained epoch : Nat) (b : Branch) : Bool :=
  decide (xs.shift + xs.width ≤ xs.inputs) && b.source.inputs == xs.inputs && b.source.epoch == epoch &&
    b.view.rows.length == xs.width && (observed xs retained == allowed xs b) &&
    Finite.all (fun j : Fin b.view.rows.length => readings xs b j == column (xs.shift+j.val) xs.inputs)

theorem link (xs : Field) (retained epoch : Nat) (b : Branch)
    (ok : check xs retained epoch b = true) :
    Translation epoch xs.width b (Matches xs retained) (output xs) := by
  simp only [check, Bool.and_eq_true] at ok
  have ⟨⟨⟨⟨⟨_, size⟩, stamp⟩, width⟩, selectedRows⟩, answer⟩ := ok
  have size := Nat.eq_of_beq_eq_true size
  have count : 2^b.source.inputs = (2^xs.inputs) := by rw [size]
  constructor
  · intro i
    rw [count]
    have eqn (hi : i < (2^xs.inputs)) :
        atRow (measured xs) i = bits xs.columns.length retained ↔ permitted epoch [b] (sample b i) := by
      have eq := Nat.eq_of_beq_eq_true selectedRows
      rw [← selected hi, show select (2^xs.inputs) (measured xs) (bits _ retained) = allowed xs b from eq]
      unfold allowed
      rw [selected hi, multiply_row, input_row (count.symm ▸ hi)]
      exact ⟨fun feasible => ⟨List.mem_cons_self, Nat.eq_of_beq_eq_true stamp, feasible⟩,
        fun h => h.2.2⟩
    exact and_congr_right eqn
  · intro i hi
    have result : atRow (readings xs b) i =
        b.view.run (b.source.system.output (sample b i).input) := by
      unfold readings
      rw [transform_row hi.1, transform_row hi.1, input_row (count.symm ▸ hi.1)]
      rfl
    funext j
    have bound : j.val < b.view.rows.length := (Nat.eq_of_beq_eq_true width).symm ▸ j.isLt
    let index : Fin b.view.rows.length := ⟨j.val, bound⟩
    have eq := Nat.eq_of_beq_eq_true (Finite.of_all answer index)
    have hj : j.val < (sample b i).branch.view.rows.length := bound
    unfold display Observation.read
    rw [dite_eq_left hj]
    unfold output bits
    rw [Nat.testBit_shiftRight]
    exact (congrFun result index).symm.trans
      ((congrArg (fun x : Nat => x.testBit i) eq).trans (column_bit (xs.shift+j.val) xs.inputs i hi.1))

def Result (xs : Field) (retained answer : Nat) :=
  Unique (Matches xs retained) (output xs) (bits xs.width answer)

def equalAt (xs : Field) (retained i : Nat) : Bool :=
  decide (i < (2^xs.inputs)) && same (atRow (measured xs) i) (bits xs.columns.length retained)

private theorem matches_iff {xs : Field} {retained i : Nat} :
    equalAt xs retained i = true ↔ Matches xs retained i := by
  simp only [equalAt, Matches, Bool.and_eq_true, decide_eq_true_eq]
  exact and_congr_right fun _ => ⟨Binary.equal, fun h => by rw [h, same_self]⟩

def confirms (xs : Field) (retained control first second epoch : Nat) (b : Branch) : Bool :=
  check xs retained epoch b && equalAt xs retained first &&
    equalAt xs control second && !equalAt xs retained second

structure Linked (xs : Field) (retained control first second epoch : Nat) (b : Branch) : Prop where
  captured : Matches xs retained first
  negative : Matches xs control second ∧ ¬ Matches xs retained second
  equivalent : ∀ answer, Contract epoch xs.width answer [b] ↔ Result xs retained answer

theorem connect (xs : Field) (retained control first second epoch : Nat) (b : Branch)
    (ok : confirms xs retained control first second epoch b = true) :
    Linked xs retained control first second epoch b := by
  simp only [confirms, Bool.and_eq_true, Bool.not_eq_true'] at ok
  obtain ⟨⟨⟨model, hit⟩, other⟩, excluded⟩ := ok
  refine ⟨matches_iff.mp hit, ⟨matches_iff.mp other, fun h => ?_⟩,
    (link xs retained epoch b model).equivalent⟩
  have imposs := matches_iff.mpr h
  rw [excluded] at imposs
  contradiction

theorem recover (xs : Field) (retained control first second epoch : Nat) (b : Branch)
    (bounded : Linked xs retained control first second epoch b) (answer : Nat)
    (proof : Contract epoch xs.width answer [b]) : Result xs retained answer :=
  (bounded.equivalent answer).mp proof

structure Disagreement (xs : Field) (retained left right : Nat) : Prop where
  first : Matches xs retained left
  second : Matches xs retained right
  different : output xs left ≠ output xs right
  excludes : ∀ answer, ¬Result xs retained answer

theorem conflict (xs : Field) (retained control first second epoch : Nat) (b : Branch)
    (bounded : Linked xs retained control first second epoch b) (left right : Nat)
    (ok : disagrees epoch xs.width [b] left right = true)
    (pair : equalAt xs retained left && equalAt xs retained right &&
      !same (output xs left) (output xs right) = true) : Disagreement xs retained left right := by
  have ⟨valids, diff⟩ := Bool.and_eq_true_iff.mp pair
  have ⟨a, c⟩ := Bool.and_eq_true_iff.mp valids
  refine ⟨matches_iff.mp a, matches_iff.mp c, fun eq => ?_, fun answer h =>
    Application.conflict epoch xs.width [b] left right ok answer ((bounded.equivalent answer).mpr h)⟩
  rw [eq, same_self] at diff
  contradiction

end Application.Storage
