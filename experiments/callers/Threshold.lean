import Init

/- Two vertices, two parallel integral rows. Displacement is relative
   to the root. This does not model word size, allocation or stopping. -/
namespace ParallelRows

def mag (x : Int) := if x < 0 then -x else x
def excess (w v d x : Int) := w * mag x + v * mag (x - d) - v * mag d
def least (w v d : Int) := if d = 0 then w + v else w - v

def FixedAt (w v d bound : Int) : Prop :=
  ∀ x, excess w v d x ≤ bound → x = 0

theorem lower {w v : Int} (positive : 0 ≤ v) (dominant : v ≤ w)
    (d x : Int) (move : x ≠ 0) : least w v d ≤ excess w v d x := by
  have unit : 1 ≤ mag x := by unfold mag; split <;> omega
  unfold least excess
  split
  next zero =>
    subst d
    have m := Int.mul_le_mul_of_nonneg_left unit (show 0 ≤ w + v by omega)
    rw [Int.mul_one, Int.add_mul] at m
    rw [Int.sub_zero, show mag 0 = 0 by decide, Int.mul_zero, Int.sub_zero]
    exact m
  next =>
    have triangle : mag d ≤ mag x + mag (x - d) := by
      unfold mag
      repeat' split
      all_goals omega
    have cost := Int.mul_le_mul_of_nonneg_left triangle positive
    have m := Int.mul_le_mul_of_nonneg_left unit (show 0 ≤ w - v by omega)
    rw [Int.mul_add] at cost
    rw [Int.mul_one, Int.sub_mul] at m
    omega

theorem attained (w v d : Int) :
    ∃ x, x ≠ 0 ∧ excess w v d x = least w v d := by
  by_cases zero : d = 0
  · subst d
    exact ⟨1, by decide, by simp [excess, least, mag]⟩
  let x : Int := if d < 0 then -1 else 1
  have unit : mag x = 1 := by unfold x; split <;> decide
  have nearer : mag (x-d) = mag d - 1 := by
    unfold x mag
    repeat' split
    all_goals omega
  refine ⟨x, by unfold x; split <;> decide, ?_⟩
  rw [excess, least, ite_eq_right zero, unit, nearer, Int.mul_sub, Int.mul_one, Int.mul_one]
  omega

theorem threshold {w v : Int} (positive : 0 ≤ v) (dominant : v ≤ w) (d bound : Int) :
    FixedAt w v d bound ↔ bound < least w v d := by
  constructor
  · intro stable
    obtain ⟨x, move, atMin⟩ := attained w v d
    have above : ¬ excess w v d x ≤ bound := fun h => move (stable x h)
    omega
  · intro h x small
    by_cases move : x = 0
    · exact move
    have gap := lower positive dominant d x move
    omega

/-- The positive move alone would have suggested a guarantee at five. -/
theorem oneSide : excess 6 1 (-1) 1 = 7 ∧ ¬ FixedAt 6 1 (-1) 5 := by
  rw [threshold (by decide) (by decide)]
  decide

theorem sharp : FixedAt 7 1 (-1) 5 ∧ ¬ FixedAt 7 1 (-1) 6 := by
  rw [threshold (by decide) (by decide), threshold (by decide) (by decide)]
  decide

end ParallelRows
#print axioms ParallelRows.lower
#print axioms ParallelRows.attained
#print axioms ParallelRows.threshold
#print axioms ParallelRows.oneSide
#print axioms ParallelRows.sharp
