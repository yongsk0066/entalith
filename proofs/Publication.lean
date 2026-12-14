import review.Publication
import proofs.Protocol
import proofs.Reader

namespace Publication

theorem enabled : Enabled := ⟨_, possible, rfl⟩

private theorem agreement (a : Reader.Left) (b : Reader.Right) (t : Bool) (j : Job)
    (w : Reader.World) (hw : region t j w) : Reader.parse w = (expected t j).byte := by
  cases t <;> cases j
  · exact a w hw trivial
  · exact b w hw trivial
  · change Reader.lower 18 w at hw
    rw [Reader.parse, hw.2]
    rfl
  · change w.exposure = 18 ∧ w.word = .rival at hw
    rw [Reader.parse, hw.2]
    rfl

theorem reports (allowed : Safety) (branchA : Reader.Left) (branchB : Reader.Right) :
    Genuine := by
  intro s path job t value seen
  have ok := allowed s path
  unfold safe at ok
  obtain ⟨left, right, _⟩ := of_decide_eq_true ok
  have slot : s.report job = .missing ∨ s.report job = tag s.newer job := by
    cases job
    · exact left
    · exact right
  rcases slot with absent | current
  · rw [absent] at seen
    contradiction
  · obtain ⟨rfl, rfl⟩ := Stamp.seen.inj (current.symm.trans seen)
    exact ⟨rfl, agreement branchA branchB _ job⟩

theorem payload (allowed : Safety) (valid : Genuine) (seen : Reader.Witness)
    (lift : Reader.Realization) (cover : Reader.Coverage) (split : Reader.Split) :
    Payload := by
  rintro ⟨t, l, r, phase⟩ path issued
  have ok := allowed _ path
  unfold safe at ok
  obtain ⟨ht, hl, hr⟩ := (of_decide_eq_true ok).2.2 issued
  change t = false at ht
  change l = .seen false .zero at hl
  change r = .seen false .zero at hr
  subst t l r
  obtain ⟨witness, lower⟩ := seen
  refine ⟨rfl, ⟨witness, lift witness lower⟩, ?_⟩
  intro w hw
  have support : CoveredBy ⟨false, .seen false .zero, .seen false .zero, phase⟩ .zero w := by
    rcases split w (cover w hw) with ha | hb
    · exact ⟨.left, rfl, ha⟩
    · exact ⟨.right, rfl, hb⟩
  refine ⟨support, ?_⟩
  obtain ⟨j, report, belongs⟩ := support
  exact (valid _ path j _ _ report).2 w belongs

theorem release (allowed : Safety) (liveCase : Enabled) (valid : Genuine) (result : Payload) :
    Release := ⟨liveCase, allowed, valid, result⟩

end Publication
