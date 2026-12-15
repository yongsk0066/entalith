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

end Entalith.Quantitative
