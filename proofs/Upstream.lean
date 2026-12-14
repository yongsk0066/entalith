import Recovery
import proofs.Reader

namespace Reader
open Qristal.Recovery

def region (j : Bool) := if j then pending 17 else lower 17

def admitted (geometry : Bool) (w : World) :=
  accepted 17 w ∧ region geometry w

def asCover : Cover admitted Bool where
  inside j g := j = g
  outer := region
  complete g _ _ := ⟨g, rfl⟩
  sound _ _ _ h eq := eq.symm ▸ h.2

theorem viaUpstream (seen : Witness) (lift : Realization) (complete : Coverage)
    (splitAB : Split) (branchA : Left) (branchB : Right) : GlobalBytes := by
  have all : ∀ j w, asCover.outer j w → some (parse w) = some 0 := by
    intro j w hw
    cases j
    · exact congrArg some (branchA w hw trivial)
    · exact congrArg some (branchB w hw trivial)
  obtain ⟨w, h⟩ := seen
  have agree := geometry_cover_payload asCover (fun v => some (parse v)) 0 all
  refine ⟨⟨w, lift w h⟩, fun v hv => Option.some.inj (agree v ?_)⟩
  rcases splitAB v (complete v hv) with l | r
  · exact ⟨false, hv, l⟩
  · exact ⟨true, hv, r⟩

end Reader
