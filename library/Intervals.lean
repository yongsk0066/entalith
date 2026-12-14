import library.Projection

namespace Entalith.Projection

variable {X Y : Type} {lower upper : X → Prop}

/-- What follows from the two bounds alone, with no constraint on the worlds
    between them. Both endpoints are possible when the bounds are ordered. -/
def Forced (lower upper : X → Prop) (decision : (X → Prop) → Prop) :=
  ∀ w : X → Prop, (∀ x, lower x → w x) → (∀ x, w x → upper x) → decision w

theorem forced_unique_iff (ordered : ∀ x, lower x → upper x)
    (observe : X → Y) (answer : Y) :
    Forced lower upper (fun w => Unique w observe answer) ↔
      ExistsIn lower ∧ Core.Holds (agreement upper observe answer) := by
  constructor
  · intro h
    exact ⟨(h lower (fun _ h => h) ordered).1, (h upper ordered (fun _ h => h)).2⟩
  · rintro ⟨seen, agree⟩ w lift cover
    exact ⟨(realize lift).rebuild seen, (narrow observe answer cover).rebuild agree⟩

theorem forced_conflict_iff (ordered : ∀ x, lower x → upper x) (observe : X → Y) :
    Forced lower upper (fun w => Conflict w observe) ↔ Conflict lower observe := by
  constructor
  · exact fun h => h lower (fun _ h => h) ordered
  · rintro ⟨x, y, hx, hy, ne⟩ w lift _
    exact ⟨x, y, lift x hx, lift y hy, ne⟩

theorem forced_empty_iff (ordered : ∀ x, lower x → upper x) :
    Forced lower upper (fun w => ¬ ExistsIn w) ↔ ¬ ExistsIn upper := by
  constructor
  · exact fun h => h upper ordered (fun _ h => h)
  · rintro empty w _ cover ⟨x, hx⟩
    exact empty ⟨x, cover x hx⟩

end Entalith.Projection
