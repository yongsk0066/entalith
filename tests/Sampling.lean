import library.sampling.Program

namespace SampleTests
open Entalith.Sampling Entalith.Quantitative

example : valid ⟨255,255,1020,1020⟩ = true ∧ rounded ⟨255,255,1020,1020⟩ = 510 := by decide
example : valid ⟨0,0,0,0⟩ = true ∧ rounded ⟨0,0,0,0⟩ = 0 := by decide
example : ¬ Calibrated ⟨256,255,1020,1020⟩ := by rw [← valid_iff]; decide
example : ¬ Calibrated ⟨255,255,1021,1020⟩ := by rw [← valid_iff]; decide
example : ¬ Calibrated ⟨1,2,2,7⟩ := by rw [← valid_iff]; decide

-- A realized six-eighth discrepancy. Reducing the bound can discard a
-- feasible rival, even with both taps strictly inside the input range.
theorem sharp :
    Calibrated ⟨1,2,3,7⟩ ∧ rounded ⟨1,2,3,7⟩ = 4 ∧
    ¬ Within (3+7) (4 * rounded ⟨1,2,3,7⟩) 5 := by
  rw [← valid_iff]
  unfold Within Between
  decide

example : possible .directed ⟨4,4⟩ ⟨1,2,3,7⟩ = true := by decide
example : possible .symmetric ⟨20,20⟩ ⟨11,10,44,40⟩ = true ∧
    (Band.contains ⟨20,20⟩ (rounded ⟨11,10,44,40⟩)) = false := by decide

example : possible .directed ⟨20,20⟩ ⟨11,10,44,40⟩ = false := by decide
example : possible .directed ⟨20,20⟩ ⟨11,10,43,39⟩ = true ∧
    Band.contains ⟨20,20⟩ (rounded ⟨11,10,43,39⟩) = false := by decide

example : possible .directed ⟨20,20⟩ ⟨8,10,33,41⟩ = true ∧
    Band.contains ⟨20,20⟩ (rounded ⟨8,10,33,41⟩) = false := by decide

-- Both endpoints are necessary. A return two eighths below the ideal
-- remains possible, as does a return six eighths above.
example : valid ⟨1,1,5,5⟩ = true ∧ ¬ Between 10 (4 * rounded ⟨1,1,5,5⟩) 1 6 := by
  unfold Between
  decide

-- Narrowing with directed error cannot retain an extra candidate.
theorem directed_subset (b : Band) (p : Taps) (h : possible .directed b p = true) :
    possible .symmetric b p = true := by
  obtain ⟨k, hit, down, up⟩ := possible_iff.mp h
  exact possible_iff.mpr ⟨k, hit, Nat.le_trans down (Nat.add_le_add_left (by decide) _), up⟩

-- The discrete screen can only remove candidates from the old interval.
theorem interval_subset (s : Screen) (b : Band) (p : Taps) (h : possible s b p = true) :
    4*b.lo ≤ p.u + p.v + 6 ∧ p.u + p.v ≤ 4*b.hi + s.down := by
  obtain ⟨k, hit, err⟩ := possible_iff.mp h
  rw [Band.contains, decide_eq_true_iff] at hit
  exact overlap err ⟨by omega, by omega⟩

-- Adding one half code on each side leaves every even return unchanged.
theorem same_candidates {k : Nat} (limit : k ≤ 255) (s : Screen) (p : Taps) :
    possible s ⟨2*k - 1, min 510 (2*k + 1)⟩ p = true ↔
    possible s ⟨2*k,2*k⟩ p = true := by
  apply possible_congr
  intro n
  unfold Band.contains
  rw [decide_eq_true_iff, decide_eq_true_iff]
  simp only [Nat.le_min]
  constructor
  · rintro ⟨lo, _, hi⟩
    constructor <;> omega
  · rintro ⟨lo, hi⟩
    exact ⟨Nat.le_trans (Nat.sub_le _ _) lo, by omega, by omega⟩

-- The error interval [82,90] intersects [76,84], but no multiple of 8
-- lies in their intersection. An odd singleton is also impossible.
example : possible .directed ⟨19,21⟩ ⟨11,10,44,40⟩ = false ∧
    possible .symmetric ⟨19,21⟩ ⟨11,10,44,40⟩ = true ∧
    possible .symmetric ⟨21,21⟩ ⟨11,10,44,40⟩ = false ∧
    rounded ⟨11,10,44,40⟩ = 22 := by decide

-- The mask can be on the left. The bias wraps from (-1)+2 to 1.
-- The implementation proof must work for every calibrated reading.
example : Implements ⟨[],[],[.const 510, .get .l0, .const 4294967295, .add,
    .get .l1, .const 2, .add, .add, .band]⟩ := implements (by decide)

-- Each of these bodies fails a different requirement of the checker.
example : recognizes ⟨[],[],[.get .l0, .get .l0, .add, .const 1, .add,
    .const 510, .band]⟩ = false := by decide
example : recognizes ⟨[],[],[.get .l1, .get .l0, .add, .const 1, .add,
    .get .l0, .const 510, .add, .band]⟩ = false := by decide
example : recognizes ⟨[],[],[.get .l1, .get .l0, .add, .const 1, .add,
    .const 254, .band]⟩ = false := by decide
example : recognizes ⟨[],[],[.get .l0, .get .l1, .add, .const 1, .add,
    .const 510, .band, .eqz]⟩ = false := by decide

-- The recognizer is sufficient. A different bias can give a valid
-- implementation even when it changes the expression before masking.
open Entalith.Wasm

private def shifted (k : Word) : Code :=
  ⟨[], [], [.get .l0, .get .l1, .add, .const k, .add, .const 510, .band]⟩

private theorem hidden (x y : Word) :
    band (Form.eval x y ⟨1,1,513⟩) 510 = band (Form.eval x y ⟨1,1,1⟩) 510 := by
  have low (n : Nat) : n &&& 510 = n % 2^9 &&& 510 := by
    have lt : n &&& 510 < 2^9 := Nat.lt_of_le_of_lt Nat.and_le_right (by decide)
    rw [← Nat.mod_eq_of_lt lt, Nat.and_mod_two_pow]
  have offsets (n : Nat) : (n + 513) % 2^32 &&& 510 = (n + 1) % 2^32 &&& 510 := by
    rw [low, low ((n + 1) % 2^32)]
    have eq : (n + 513) % 2^32 % 2^9 = (n + 1) % 2^32 % 2^9 := by omega
    rw [eq]
  apply Fin.ext
  exact offsets (1 * x.val + 1 * y.val)

theorem conservative : recognizes (shifted 513) = false ∧ Implements (shifted 513) := by
  refine ⟨by decide, ?_⟩
  intro m p cal
  have base : Implements (shifted 1) := implements (by decide)
  obtain ⟨_,_,run,value,error⟩ := base m p cal
  have first := Masked.sound (c := shifted 1) (u := ⟨1,1,1⟩) (v := ⟨0,0,510⟩)
    rfl m (input p.x) (input p.y)
  have second := Masked.sound (c := shifted 513) (u := ⟨1,1,513⟩) (v := ⟨0,0,510⟩)
    rfl m (input p.x) (input p.y)
  rw [Form.constant] at first second
  rw [hidden] at second
  cases (run.unique first).2
  exact ⟨_,_,second,value,error⟩

end SampleTests
