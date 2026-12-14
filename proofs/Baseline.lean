import review.Reader

/- Two separate routes to the identical, independently stated goal. -/
namespace Reader

theorem byHand : GlobalBytes := by
  refine ⟨⟨⟨17, .left⟩, rfl, .inl rfl⟩, ?_⟩
  rintro ⟨_, word⟩ ⟨_, hw⟩
  change word = .left ∨ word = .right at hw
  rcases hw with rfl | rfl <;> rfl

def NoRival : Prop := ¬ ∃ w, accepted 17 w ∧ parse w ≠ 0x00

theorem feasible : Feasible := ⟨⟨17, .right⟩, rfl, .inr rfl⟩

theorem noRival : NoRival := by
  rintro ⟨⟨_, word⟩, ⟨_, hw⟩, hne⟩
  change word = .left ∨ word = .right at hw
  rcases hw with rfl | rfl <;> exact hne rfl

theorem exclude (seen : Feasible) (absent : NoRival) : GlobalBytes := by
  have h := Entalith.Projection.exclusion (s := accepted 17) (observe := parse)
    (answer := 0x00) seen absent
  exact ⟨h.1, fun w hw => h.2 w hw trivial⟩

end Reader
