namespace Entalith.Quantitative

/-- Closed absolute error in a common integral scale. No truncated subtraction. -/
def Within (x y error : Nat) : Prop := x ≤ y + error ∧ y ≤ x + error

variable {X : Type}

/-- The input relation can describe, for example, a pair in the maximum norm.
    K includes any change of measurement units. -/
def LipschitzOn (domain : X → Prop) (near : X → X → Nat → Prop)
    (f : X → Nat) (k : Nat) : Prop :=
  ∀ x y e, domain x → domain y → near x y e → Within (f x) (f y) (k * e)

theorem compose {domain : X → Prop} {near : X → X → Nat → Prop}
    {f : X → Nat} {k ε δ measured : Nat} {ideal approx : X}
    (stable : LipschitzOn domain near f k)
    (inside : domain ideal) (also : domain approx)
    (first : near ideal approx ε) (second : Within (f approx) measured δ) :
    Within (f ideal) measured (δ + k * ε) := by
  have propagated := stable ideal approx ε inside also first
  unfold Within at propagated second ⊢
  constructor <;> omega

/-- Disjoint intervals justify an exclusion by contraposition. -/
theorem overlap {ideal measured error lo hi : Nat}
    (bound : Within ideal measured error) (observed : lo ≤ measured ∧ measured ≤ hi) :
    lo ≤ ideal + error ∧ ideal ≤ hi + error := by
  unfold Within at bound
  constructor <;> omega

end Entalith.Quantitative
