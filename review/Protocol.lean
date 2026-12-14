import library.Protocol

namespace Publication
open Entalith.Protocol

inductive Job where
  | left | right
  deriving DecidableEq

inductive Answer where
  | zero | rival
  deriving DecidableEq

def Answer.byte : Answer → Nat
  | .zero => 0x00
  | .rival => 0x11

inductive Stamp where
  | missing
  | seen (newer : Bool) (value : Answer)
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
  | report (newer : Bool) (job : Job) (value : Answer)
  | pause | resume | issue | advance | idle
  deriving DecidableEq

def start (newer : Bool) : State := ⟨newer, .missing, .missing, .running⟩

/-- Expected answers are a property of this finite fixture. Each one must
    agree with the independent reader interpretation of the corresponding job. -/
def expected (newer : Bool) : Job → Answer
  | .left => .zero
  | .right => if newer then .rival else .zero

def tag (newer : Bool) (job : Job) := Stamp.seen newer (expected newer job)

def State.report (s : State) : Job → Stamp
  | .left => s.left
  | .right => s.right

def accept (s : State) (newer : Bool) (job : Job) (value : Answer) : State :=
  match job with
  | .left => {s with left := .seen newer value}
  | .right => {s with right := .seen newer value}

/-- The join checks the two actual values. Freshness is enforced at receipt
    and by clearing both slots on advance. -/
def agreed (s : State) : Option Answer :=
  match s.left, s.right with
  | .seen _ a, .seen _ b => if a = b then some a else none
  | _, _ => none

def step (s : State) : Event → State
  | .advance => if s.newer then s else start true
  | .pause => if s.phase = .running then {s with phase := .paused} else s
  | .resume => if s.phase = .paused then {s with phase := .running} else s
  | .report newer job value =>
    if s.phase = .running ∧ newer = s.newer ∧ value = expected newer job then
      accept s newer job value
    else s
  | .issue =>
    if s.phase = .running ∧ (agreed s).isSome then {s with phase := .issued} else s
  | .idle => s

def safe (s : State) : Bool :=
  decide ((s.left = .missing ∨ s.left = tag s.newer .left) ∧
    (s.right = .missing ∨ s.right = tag s.newer .right) ∧
    (s.phase = .issued →
      s.newer = false ∧ s.left = .seen false .zero ∧ s.right = .seen false .zero))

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
    | none => (pair.1, tag pair.1.newer .left)
  safe pair := safe pair.1 && decide (pair.1.phase = .issued → pair.2 = .seen false .zero)

def ThreeJobs : Prop := Always third

end Publication
