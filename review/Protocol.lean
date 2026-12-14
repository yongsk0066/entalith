import library.Protocol

namespace Publication
open Entalith.Protocol

inductive Job where
  | left | right
  deriving DecidableEq

inductive Stamp where
  | missing | at17 | at18
  deriving DecidableEq

inductive Phase where
  | running | paused | issued
  deriving DecidableEq

structure State where
  newer : Bool
  left : Stamp
  right : Stamp
  phase : Phase
  deriving DecidableEq

inductive Event where
  | report (newer : Bool) (job : Job)
  | pause | resume | issue | advance | idle
  deriving DecidableEq

def start (newer : Bool) : State := ⟨newer, .missing, .missing, .running⟩
def tag (newer : Bool) : Stamp := if newer then .at18 else .at17

/-- The left job reports 00 in both exposures. The right reports 00 in 17
    and 11 in 18. A single epoch advance invalidates both reports. -/
def accept (s : State) (newer : Bool) (job : Job) : State :=
  match job with
  | .left => {s with left := tag newer}
  | .right => {s with right := tag newer}

def step (s : State) : Event → State
  | .advance => if s.newer then s else start true
  | .pause => if s.phase = .running then {s with phase := .paused} else s
  | .resume => if s.phase = .paused then {s with phase := .running} else s
  | .report newer job =>
    if s.phase = .running ∧ newer = s.newer then accept s newer job else s
  | .issue =>
    if s.phase = .running ∧ s.left ≠ .missing ∧ s.right = .at17 then
      {s with phase := .issued}
    else s
  | .idle => s

def safe (s : State) : Bool :=
  decide (s.phase = .issued → s.newer = false ∧ s.left = .at17 ∧ s.right = .at17)

def protocol : Model State Event where
  initial s := decide (s = start false)
  step := step
  safe := safe

def Safety : Prop := Always protocol

/-- Stronger, separate claims used only to demonstrate the scope boundary. -/
def Progress : Prop := ∀ trace : Nat → State, trace 0 = start false →
  (∀ n, ∃ e, trace (n+1) = step (trace n) e) → ∃ n, (trace n).phase = .issued

def third : Model (State × Stamp) (Option Event) where
  initial pair := decide (pair = (start false, .missing))
  step pair e := match e with
    | some event => (step pair.1 event, pair.2)
    | none => (pair.1, tag pair.1.newer)
  safe pair := safe pair.1 && decide (pair.1.phase = .issued → pair.2 = .at17)

def ThreeJobs : Prop := Always third

end Publication
