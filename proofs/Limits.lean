import proofs.Recovery
import library.Intervals

namespace Reader
open Entalith.Projection

/-- Precision can fail without a false decision. A direct proof still works on
    the real model when an interval admits a competing explanation. -/
theorem insufficient (answer : GlobalBytes) : BoundsLimit := by
  refine ⟨realizeLeft, fun _ h => h.1, answer, ?_⟩
  intro all
  have ordered : ∀ w, lower 17 w → sameFrame w := fun _ h => h.1
  have h : Forced (lower 17) sameFrame (fun s => Unique s parse 0x00) := by
    intro s inner outer
    have u := all s inner outer
    exact ⟨u.1, fun w hw _ => u.2 w hw⟩
  have agree := ((forced_unique_iff ordered parse 0x00).mp h).2
  exact (by decide : (0x11 : Nat) ≠ 0x00) (agree ⟨17, .rival⟩ rfl trivial)

end Reader
