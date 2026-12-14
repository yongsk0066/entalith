import proofs.Publication

namespace Publication.Controls
open Entalith.Protocol
set_option maxRecDepth 4096

example : states.values.length = 150 := rfl
example : events.values.length = 13 := rfl
example : (states.values.filter invariant).length = 17 := rfl
example : (states.values.filter fun s => invariant s && decide (s.phase = .issued)).length = 1 := rfl

example : ¬ Initial protocol {certificate with inv := fun _ => false} := by unfold Initial; decide +kernel
example : ¬ Adequate protocol {certificate with inv := fun _ => true} := by unfold Adequate; decide +kernel

-- Remove just the freshness check. Keep the content check for the reported epoch.
def stale : Model State Event :=
  {protocol with step := fun s e => match e with
    | .report t j a =>
      if s.phase = .running ∧ a = expected t j then accept s t j a else s
    | _ => step s e}

example : ¬ Closed stale certificate := by unfold Closed; decide +kernel

def delayed : List Event :=
  [.advance, .report true .left .zero, .report false .right .zero, .issue]

example : (delayed.foldl step (start false)).phase = .running := rfl
example : (delayed.foldl stale.step (start false)).phase = .issued := rfl

-- Same exposure but wrong content is a separate failure.
def unchecked : Model State Event :=
  {protocol with step := fun s e => match e with
    | .report t j a => if s.phase = .running ∧ t = s.newer then accept s t j a else s
    | _ => step s e}

def forged : List Event :=
  [.advance, .report true .left .zero, .report true .right .zero, .issue]

example : (forged.foldl step (start false)).right = .missing := rfl
example : (forged.foldl unchecked.step (start false)).phase = .issued := rfl

example : ¬ Always stale := by
  intro h
  have path := (Reachable.initial (m := stale) (s := start false) rfl).run delayed
  have bad : false = true := h _ path
  cases bad

example : ¬ Always unchecked := by
  intro h
  have path := (Reachable.initial (m := unchecked) (s := start false) rfl).run forged
  have bad : false = true := h _ path
  cases bad

private theorem conflictingPayload (s : State) (h : s.newer = true) : ¬ Published s := by
  intro correct
  have rival : worlds s ⟨18, .rival⟩ := by
    rw [worlds, h]
    exact ⟨rfl, Or.inr rfl⟩
  exact (by decide : (0x11 : Nat) ≠ 0) (correct.2.2 _ rival).2

example : ¬ Published (delayed.foldl stale.step (start false)) := conflictingPayload _ rfl
example : ¬ Published (forged.foldl unchecked.step (start false)) := conflictingPayload _ rfl

-- Issuing on the epoch alone cannot establish the new payload condition.
def loose : Model State Event :=
  {protocol with step := fun s e => match e with
    | .issue => if s.phase = .running ∧ s.newer = false then {s with phase := .issued} else s
    | _ => step s e}

def emptyIssue := loose.step (start false) .issue

example : Reachable loose emptyIssue ∧ emptyIssue.phase = .issued ∧ ¬ Published emptyIssue :=
  ⟨(Reachable.initial (m := loose) (s := start false) rfl).next .issue, rfl,
    fun ok => (by decide : none ≠ some Answer.zero) ok.1⟩

-- Agreement on two values alone is insufficient if the right stamp is stale.
def mismatched : State := ⟨false, .seen false .zero, .seen true .zero, .issued⟩
example : agreed mismatched = some .zero ∧ ¬ Published mismatched := by
  refine ⟨rfl, ?_⟩
  intro ok
  obtain ⟨job, seen, regionOK⟩ := (ok.2.2 ⟨17, .right⟩ ⟨rfl, .inr rfl⟩).1
  cases job with
  | left =>
    change Reader.lower 17 ⟨17, .right⟩ at regionOK
    exact Reader.Word.noConfusion regionOK.2
  | right => exact Bool.noConfusion (Stamp.seen.inj seen).1

example : step ⟨false, .seen false .zero, .seen false .zero, .paused⟩ .issue =
    ⟨false, .seen false .zero, .seen false .zero, .paused⟩ := rfl
example : step ⟨false, .seen false .zero, .missing, .running⟩ .issue =
    ⟨false, .seen false .zero, .missing, .running⟩ := rfl
example : step ⟨false, .seen false .zero, .seen false .zero, .issued⟩ .advance = start true := rfl
example : step ⟨true, .seen true .zero, .seen true .rival, .running⟩ .issue =
    ⟨true, .seen true .zero, .seen true .rival, .running⟩ := rfl

example : ¬ Progress := noProgress
example : ¬ ThreeJobs := pendingThird

-- Export every transition for comparison to the independent Python model.
private def slot : Stamp → Nat
  | .missing => 0
  | .seen t v => 1 + (if t then 2 else 0) + (if v = .zero then 0 else 1)

def number (s : State) : Nat :=
  let p := match s.phase with
    | .running => 0
    | .paused => 1
    | .issued => 2
  (((if s.newer then 1 else 0) * 5 + slot s.left) * 5 + slot s.right) * 3 + p

end Publication.Controls

open Publication Publication.Controls

def main : IO Unit := do
  for s in states.values do
    let row := [number s, (protocol.initial s).toNat, (invariant s).toNat, (safe s).toNat]
    let edges := events.values.map (fun e => number (step s e))
    IO.println (String.intercalate " " ((row ++ edges).map toString))
