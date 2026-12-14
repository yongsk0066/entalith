import review.Publication
import proofs.Protocol
import proofs.Baseline

namespace Publication

theorem enabled : Enabled := ⟨_, possible, rfl⟩

theorem release (allowed : Safety) (liveCase : Enabled) (payload : Reader.GlobalBytes) :
    Release := by
  refine ⟨liveCase, allowed, ?_⟩
  intro s path issued
  have ok : safe s = true := allowed s path
  unfold safe at ok
  have epoch := (of_decide_eq_true ok issued).1
  unfold worlds
  rw [epoch]
  exact payload

end Publication
