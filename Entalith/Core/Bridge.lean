import Entalith.Core.Claim

namespace Entalith.Core

universe u v w

variable {X : Type u} {Y : Type v} {Z : Type w}

/-- Cover all applicable concrete subjects. Preserve the guarantee for each
    related pair. Both directions are needed to use an abstract theorem. -/
structure Bridge (concrete : Claim X) (abstract : Claim Y) (rel : X → Y → Prop) : Prop where
  cover : ∀ x, concrete.applies x → ∃ y, abstract.applies y ∧ rel x y
  preserve : ∀ x y, rel x y → abstract.guarantees y → concrete.guarantees x

variable {c : Claim X} {s : Claim Y} {t : Claim Z}
variable {r : X → Y → Prop} {q : Y → Z → Prop}

/-- M2. Coverage also requires the abstract assumptions for the chosen subject. -/
theorem bridge_sound (b : Bridge c s r) (hs : Holds s) : Holds c := by
  intro x d a
  obtain ⟨y, hy, hxy⟩ := b.cover x ⟨d, a⟩
  exact b.preserve x y hxy (hs y hy.1 hy.2)

theorem Bridge.trans (b : Bridge c s r) (a : Bridge s t q) :
    Bridge c t (fun x z => ∃ y, r x y ∧ q y z) := by
  constructor
  · intro x hx
    obtain ⟨y, hy, hxy⟩ := b.cover x hx
    obtain ⟨z, hz, hyz⟩ := a.cover y hy
    exact ⟨z, hz, y, hxy, hyz⟩
  · rintro x z ⟨y, hxy, hyz⟩ h
    exact b.preserve x y hxy (a.preserve y z hyz h)

theorem Bridge.realized (b : Bridge c s r) (hc : Realized c) : Realized s := by
  obtain ⟨x, hx⟩ := hc
  obtain ⟨y, hy, _⟩ := b.cover x hx
  exact ⟨y, hy⟩

end Entalith.Core
