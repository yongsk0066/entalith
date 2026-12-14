import review.Protocol
import review.Reader

namespace Publication
open Entalith.Protocol

def worlds (s : State) : Reader.World → Prop :=
  if s.newer then Reader.conflicting else Reader.accepted 17

def Enabled : Prop := ∃ s, Reachable protocol s ∧ s.phase = .issued

/-- Issuance must be possible. On every issuance a feasible world exists
    and the exposed byte is correct for every permitted word at that epoch. -/
def Release : Prop :=
  Enabled ∧ Safety ∧ ∀ s, Reachable protocol s → s.phase = .issued →
    (∃ w, worlds s w) ∧ (∀ w, worlds s w → Reader.parse w = 0x00)

end Publication
