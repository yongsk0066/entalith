import experiments.sampling.Continuation

/- Experimental lemmas. A controller can ignore a refused action. A strict
   history cannot. No stored state is passed to a verifier. -/
namespace CutStudy
open Entalith.Search Entalith.Sampling ContinuationStudy

variable {X : Type} (d : Space X) (l : Limit) (s : State X)

theorem successAt (events : List Event) (n : Nat) (last : State X) :
    run d l s events = .ok last ↔
    ∃ mid, run d l s (events.take n) = .ok mid ∧
      run d l mid (events.drop n) = .ok last := by
  have split := replayAppend d l s (events.take n) (events.drop n)
  rw [List.take_append_drop] at split
  rw [split]
  cases run d l s (events.take n) <;> simp

theorem refusalAt (events : List Event) (n : Nat) (why : Failure) :
    run d l s events = .error why ↔
    run d l s (events.take n) = .error why ∨
      ∃ mid, run d l s (events.take n) = .ok mid ∧
        run d l mid (events.drop n) = .error why := by
  have split := replayAppend d l s (events.take n) (events.drop n)
  rw [List.take_append_drop] at split
  rw [split]
  cases run d l s (events.take n) <;> simp

/-- An exact failure has a successful prefix ending immediately before
    the failing step. Later edits cannot turn this prefix into a success
    without changing the refused event or its context. -/
theorem firstRefusal (events : List Event) (why : Failure)
    (bad : run d l s events = .error why) :
    ∃ prior e rest mid, events = prior ++ e :: rest ∧
      run d l s prior = .ok mid ∧ step d l mid e = .error why := by
  induction events generalizing s with
  | nil => cases bad
  | cons e es ih =>
    cases h : step d l s e with
    | error reason =>
      simp [run, h] at bad
      exact ⟨[], e, es, s, rfl, rfl, bad ▸ h⟩
    | ok next =>
      simp [run, h] at bad
      obtain ⟨prior, event, rest, mid, rfl, ok, fail⟩ := ih next bad
      exact ⟨e :: prior, event, rest, mid, rfl, by simp [run, h, ok], fail⟩

theorem strictDrive (events : List Event) (mid : State X) (ok : run d l s events = .ok mid) :
    drive d l s events = mid := by
  induction events generalizing s with
  | nil => exact Except.ok.inj ok
  | cons e es ih =>
    cases h : step d l s e with
    | error reason => simp [run, h] at ok
    | ok next =>
      simp [run, h] at ok
      simpa [drive, attempt, h] using ih next ok

/-- Wherever a refused action can be inserted in a successful trace,
    no predicate on the complete final state recognizes strict histories. -/
theorem noStateTest {prior rest : List Event} {mid last : State X}
    {e : Event} {why : Failure} (before : run d l s prior = .ok mid)
    (rejected : step d l mid e = .error why) (after : run d l mid rest = .ok last) :
    ¬ ∃ accept : State X → Prop, ∀ events,
      accept (drive d l s events) ↔ ∃ t, run d l s events = .ok t := by
  rintro ⟨accept, law⟩
  have yes : run d l s (prior ++ rest) = .ok last := by
    rw [replayAppend, before]
    exact after
  have no : run d l s (prior ++ e :: rest) = .error why := by
    simp [replayAppend, before, run, rejected]
  have equal : drive d l s (prior ++ e :: rest) = drive d l s (prior ++ rest) := by
    have priorOK := strictDrive d l s prior mid before
    unfold drive at priorOK ⊢
    simp only [List.foldl_append, priorOK, List.foldl_cons]
    simp [attempt, rejected]
  have good := (law _).mpr ⟨last, yes⟩
  rw [← equal] at good
  obtain ⟨t, ok⟩ := (law _).mp good
  rw [no] at ok
  contradiction

/-- Bind the exact question and history in the proposition. Its constructor
    supplies both the image link and a strict replay equality. -/
structure Prefix (i : Image) (q : Scene) (jobs : Schedule) (mid : State World) : Prop where
  linked : Ready i q
  ran : play q jobs = .ok mid

theorem finish {i : Image} {q : Scene} {jobs : Schedule} {mid last : State World}
    {rest : List Event} {answer : Answer} (checked : Prefix i q jobs mid)
    (next : run (q.space jobs.screen) ⟨q.epoch, jobs.budget⟩ mid rest = .ok last)
    (idle : last.control.lease = none) (result : last.work.infer World.byte = some answer) :
    Contract i q answer :=
  resolveAt (continueCover checked.linked checked.ran next) idle result

open PairReference
set_option maxRecDepth 8192

def saved : Schedule := ⟨6, .symmetric, paused⟩
theorem previous : Prefix image scene saved atPause := ⟨ready, reached⟩
theorem derived : Contract image scene (.unique 0) :=
  finish (rest := suffix) (last := atAnswer) previous rfl rfl rfl

theorem twoResumes :
    let space := scene.space .symmetric
    let limit : Limit := ⟨17,6⟩
    ¬ ∃ accept : State World → Prop, ∀ events,
      accept (drive space limit (start space limit) events) ↔
      ∃ t, run space limit (start space limit) events = .ok t :=
  noStateTest (scene.space .symmetric) ⟨17,6⟩ _ (prior := paused ++ [.resume 17])
    (rest := suffix.drop 1) (mid := {atPause with control := {atPause.control with paused := false}})
    (last := atAnswer) (e := .resume 17) (why := .refused .running) rfl rfl rfl

def original := Prefix image scene saved atPause
def epoch := Prefix image {scene with epoch := 18} saved atPause
def order := Prefix image {scene with worlds := [twin, a, rival]} saved atPause
def budget := Prefix image scene {saved with budget := 7} atPause
def screen := Prefix image scene {saved with screen := .directed} atPause
def band := Prefix image {scene with band := ⟨19,21⟩} saved atPause
def rivalBand := Prefix image {scene with band := ⟨20,24⟩} saved atPause
def bytes := Prefix {image with packed := image.packed + 1} scene saved atPause
def event := Prefix image scene {saved with events := paused.dropLast ++ [.pause 18]} atPause
def state := Prefix image scene saved atAnswer

/-- These two changes happen to preserve the reached state. Re-establish
    their obligations instead of substituting the old indexed proof. -/
theorem checkedScreen : screen := ⟨ready, rfl⟩
theorem checkedBand : band := ⟨calibrate _ _ rfl, rfl⟩

end CutStudy
