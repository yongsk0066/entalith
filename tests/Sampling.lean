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

end SampleTests
