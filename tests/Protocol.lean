import proofs.Publication

namespace Publication.Controls
open Entalith.Protocol

example : states.values.length = 54 := rfl
example : events.values.length = 9 := rfl
example : (states.values.filter invariant).length = 17 := rfl
example : (states.values.filter fun s => invariant s && decide (s.phase = .issued)).length = 1 := rfl

example : ¬ Initial protocol {certificate with inv := fun _ => false} := by unfold Initial; decide +kernel
example : ¬ Adequate protocol {certificate with inv := fun _ => true} := by unfold Adequate; decide +kernel

def stale : Model State Event :=
  {protocol with step := fun s e => match e with
    | .report newer job => if s.phase = .running then accept s newer job else s
    | _ => step s e}

example : ¬ Closed stale certificate := by unfold Closed; decide +kernel

-- If old evidence is accepted after advancing, the two stamps can disagree.
def delayed : List Event :=
  [.advance, .report true .left, .report false .right, .issue]

example : (delayed.foldl step (start false)).phase = .running := rfl
example : ¬ Always stale := by
  intro h
  have path := (Reachable.initial (m := stale) (s := start false) rfl).run delayed
  have bad : false = true := h _ path
  cases bad

example : step ⟨false, .at17, .at17, .paused⟩ .issue =
    ⟨false, .at17, .at17, .paused⟩ := rfl
example : step ⟨false, .at17, .missing, .running⟩ .issue =
    ⟨false, .at17, .missing, .running⟩ := rfl
example : step ⟨false, .at17, .at17, .issued⟩ .advance = start true := rfl
example : step ⟨true, .at18, .at18, .running⟩ .issue =
    ⟨true, .at18, .at18, .running⟩ := rfl

example : ¬ Progress := noProgress
example : ¬ ThreeJobs := pendingThird

end Publication.Controls
