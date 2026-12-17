import experiments.application.Translation
import library.codebook.Contract

/- The author worked with ordinary binary equations. Relate that exact
   question to each archived row, including the rows that do not fit. -/
namespace Application.Literal
open Entalith Binary Observation Codebook

def row (width shift : Nat) (t : Table) (q : Query) (b : Branch) (i : Nat) : Bool :=
  let x := sample b i
  let accepts := fits t.epoch x
  decide (hit t q i = accepts) && (!accepts ||
    same (display width x) (bits width ((i &&& q.project) >>> shift)))

def check (t : Table) (q : Query) (b : Branch) : Bool :=
  b.source.inputs == 8 && q.project == 224 && eachByte (row 3 5 t q b)

structure Corresponds (t : Table) (q : Query) (b : Branch) : Prop where
  table : Codebook.Contract t q
  width : b.source.inputs = 8
  bank : q.project = 224
  rows : Translation t.epoch 3 b (Fits t q) (fun i => bits 3 ((i &&& q.project) / 32))
  guarantee : ∀ answer, Observation.Contract t.epoch 3 answer [b] ↔
    Projection.Unique (Fits t q) (fun i => bits 3 ((i &&& q.project) / 32)) (bits 3 answer)

theorem translate (width shift : Nat) (t : Table) (q : Query) (b : Branch)
    (table : Codebook.Contract t q) (size : b.source.inputs = 8)
    (rows : eachByte (row width shift t q b) = true) :
    Translation t.epoch width b (Fits t q) (fun i => bits width ((i &&& q.project) >>> shift)) := by
  have eqn (i : Nat) (hi : i < 256) :
      hit t q i = fits t.epoch (sample b i) := by
    have both := Bool.and_eq_true_iff.mp (eachByte_sound rows i hi)
    exact of_decide_eq_true both.1
  constructor
  · intro i
    rw [size]
    have criterion (bound : i < 256) : Fits t q i ↔ permitted t.epoch [b] (sample b i) := by
      rw [← hit_iff table.1, eqn i bound]
      exact fits_iff
    exact ⟨fun h => ⟨h.1, (criterion h.1).mp h⟩, fun h => (criterion h.1).mpr h.2⟩
  · intro i h
    have sameBits := (Bool.and_eq_true_iff.mp (eachByte_sound rows i h.1)).2
    have allowed := (eqn i h.1).symm.trans ((hit_iff table.1 q i).mpr h)
    simp only [allowed, Bool.not_true, Bool.false_or] at sameBits
    exact Binary.equal sameBits

theorem link (t : Table) (q : Query) (b : Branch) (table : Codebook.Contract t q)
    (ok : check t q b = true) : Corresponds t q b := by
  have ⟨header, rows⟩ := Bool.and_eq_true_iff.mp ok
  have ⟨width, bank⟩ := Bool.and_eq_true_iff.mp header
  have size := Nat.eq_of_beq_eq_true width
  have h := translate 3 5 t q b table size rows
  simp only [Nat.shiftRight_eq_div_pow] at h
  exact ⟨table, size, Nat.eq_of_beq_eq_true bank, h, h.equivalent⟩

end Application.Literal
