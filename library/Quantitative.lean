namespace Entalith.Quantitative

/-- Directional absolute error in a common integral scale. The measured
    value may fall below the ideal by down or exceed it by up. -/
def Between (ideal measured down up : Nat) : Prop :=
  ideal ≤ measured + down ∧ measured ≤ ideal + up

def Within (ideal measured error : Nat) : Prop := Between ideal measured error error

variable {X : Type}

/-- The input relation can describe, for example, a pair in the maximum norm.
    K includes any change of measurement units. -/
def LipschitzOn (domain : X → Prop) (near : X → X → Nat → Prop)
    (f : X → Nat) (k : Nat) : Prop :=
  ∀ x y e, domain x → domain y → near x y e → Within (f x) (f y) (k * e)

theorem compose {domain : X → Prop} {near : X → X → Nat → Prop}
    {f : X → Nat} {k ε down up measured : Nat} {ideal approx : X}
    (stable : LipschitzOn domain near f k)
    (inside : domain ideal) (also : domain approx)
    (first : near ideal approx ε) (second : Between (f approx) measured down up) :
    Between (f ideal) measured (down + k * ε) (up + k * ε) := by
  have propagated := stable ideal approx ε inside also first
  unfold Within at propagated
  unfold Between at propagated second ⊢
  constructor <;> omega

/-- Disjoint intervals justify an exclusion by contraposition. -/
theorem overlap {ideal measured down up lo hi : Nat}
    (bound : Between ideal measured down up) (observed : lo ≤ measured ∧ measured ≤ hi) :
    lo ≤ ideal + up ∧ ideal ≤ hi + down := by
  unfold Between at bound
  constructor <;> omega

/-- A measurement must lie in the observed interval, the error
    interval and the set of multiples of the instrument's stride.
    Check the greatest multiple at or below both upper endpoints. -/
def gridOverlap (stride lo hi ideal down up : Nat) : Bool :=
  let last := min hi (ideal + up) / stride * stride
  decide (lo ≤ last ∧ ideal ≤ last + down)

theorem gridOverlap_iff {stride lo hi ideal down up : Nat} (pos : 0 < stride) :
    gridOverlap stride lo hi ideal down up = true ↔
    ∃ k, (lo ≤ k * stride ∧ k * stride ≤ hi) ∧ Between ideal (k * stride) down up := by
  let cap := min hi (ideal + up)
  have bounds := Nat.le_min.mp (Nat.div_mul_le_self cap stride)
  unfold gridOverlap
  rw [decide_eq_true_iff]
  constructor
  · rintro ⟨loOk, below⟩
    exact ⟨cap / stride, ⟨loOk, bounds.1⟩, below, bounds.2⟩
  · rintro ⟨k, ⟨lower, upper⟩, below, above⟩
    have fits : k * stride ≤ cap := Nat.le_min.mpr ⟨upper, above⟩
    have largest := Nat.mul_le_mul_right stride ((Nat.le_div_iff_mul_le pos).mpr fits)
    exact ⟨Nat.le_trans lower largest, Nat.le_trans below (Nat.add_le_add_right largest _)⟩

end Entalith.Quantitative
