import review.Protocol
import review.Reader

namespace Publication
open Entalith.Protocol

def worlds (s : State) : Reader.World → Prop :=
  if s.newer then Reader.conflicting else Reader.accepted 17

/-- The two jobs summarize different parts of the observation. A summary
    may include extra words, such as the right job's twin at exposure 17. -/
def region : Bool → Job → Reader.World → Prop
  | false, .left => Reader.lower 17
  | false, .right => Reader.pending 17
  | true, .left => Reader.lower 18
  | true, .right => fun w => w.exposure = 18 ∧ w.word = .rival

def Enabled : Prop := ∃ s, Reachable protocol s ∧ s.phase = .issued

/-- Every stored report must be current and true throughout its job's region,
    even on a path that pauses or never issues a result. -/
def Genuine : Prop := ∀ s, Reachable protocol s → ∀ j t a,
  s.report j = .seen t a → t = s.newer ∧ ∀ w, region t j w → Reader.parse w = a.byte

def CoveredBy (s : State) (a : Answer) (w : Reader.World) : Prop :=
  ∃ j, s.report j = .seen s.newer a ∧ region s.newer j w

/-- The issued answer must come from matching reports. Every feasible word
    has a supporting report and parses to that same answer. -/
def Published (s : State) : Prop :=
  agreed s = some .zero ∧ (∃ w, worlds s w) ∧
  ∀ w, worlds s w → CoveredBy s .zero w ∧ Reader.parse w = Answer.zero.byte

def Payload : Prop := ∀ s, Reachable protocol s → s.phase = .issued → Published s

def Release : Prop := Enabled ∧ Safety ∧ Genuine ∧ Payload

end Publication
