import review.Protocol

namespace Publication
open Entalith.Protocol

def epochs : List Bool := [false, true]
def stamps : List Stamp := [.missing, .at17, .at18]
def phases : List Phase := [.running, .paused, .issued]

def states : Cover State where
  values := epochs.flatMap fun t => stamps.flatMap fun l =>
    stamps.flatMap fun r => phases.map (fun p => ⟨t, l, r, p⟩)
  complete := by
    rintro ⟨t, l, r, p⟩
    have tagIn : ∀ tag, tag ∈ stamps := by intro tag; cases tag <;> decide
    refine List.mem_flatMap.mpr ⟨t, ?_, List.mem_flatMap.mpr ⟨l, tagIn l,
      List.mem_flatMap.mpr ⟨r, tagIn r, List.mem_map.mpr ⟨p, ?_, rfl⟩⟩⟩⟩
    · cases t <;> decide
    · cases p <;> decide

def events : Cover Event where
  values := [.report false .left, .report false .right, .report true .left, .report true .right,
    .pause, .resume, .issue, .advance, .idle]
  complete := by
    intro e
    cases e with
    | report t j => cases t <;> cases j <;> decide
    | _ => decide

def invariant (s : State) : Bool :=
  decide ((s.left = .missing ∨ s.left = tag s.newer) ∧
    (s.right = .missing ∨ s.right = tag s.newer) ∧
    (s.phase = .issued → s.left ≠ .missing ∧ s.right = .at17))

def certificate : Evidence State Event := ⟨states, events, invariant⟩

def Start : Prop := Initial protocol certificate
def Closure : Prop := Closed protocol certificate
def Permission : Prop := Adequate protocol certificate

theorem startOK : Start := rfl
theorem closed : Closure := rfl
theorem permitted : Permission := rfl

/-- Produce a trace for every proposed invariant state. This reverse direction
    is specific to the fixture and is unnecessary for the general safety rule. -/
def trace (s : State) : List Event :=
  (if s.newer then [.advance] else []) ++
  (if s.left = .missing then [] else [.report s.newer .left]) ++
  (if s.right = .missing then [] else [.report s.newer .right]) ++
  (match s.phase with
   | .running => []
   | .paused => [.pause]
   | .issued => [.issue])

theorem exactSet (s : State) : Reachable protocol s ↔ invariant s = true := by
  refine ⟨fun h => Entalith.Protocol.induction protocol certificate startOK closed s h trivial, ?_⟩
  intro h
  have tested : states.values.all (fun x =>
    !invariant x || decide ((trace x).foldl protocol.step (start false) = x)) = true := rfl
  have ok := List.all_eq_true.mp tested s (states.complete s)
  rw [h] at ok
  have reached : (trace s).foldl protocol.step (start false) = s := of_decide_eq_true ok
  exact reached ▸ (Reachable.initial (m := protocol) (s := start false) rfl).run (trace s)

theorem possible : Reachable protocol ⟨false, .at17, .at17, .issued⟩ :=
  (((Reachable.initial (m := protocol) (s := start false) rfl).next
    (.report false .left)).next (.report false .right)).next .issue

theorem noProgress : ¬ Progress := by
  intro progress
  obtain ⟨_, issued⟩ := progress (fun _ => start false) rfl (fun _ => ⟨.idle, rfl⟩)
  cases issued

theorem pendingThird : ¬ ThreeJobs := by
  intro h
  have first := Reachable.initial (m := third) (s := (start false, .missing)) rfl
  have both := (first.next (some (.report false .left))).next (some (.report false .right))
  have bad : false = true := h _ (both.next (some .issue))
  cases bad

end Publication
