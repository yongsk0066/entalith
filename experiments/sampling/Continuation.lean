import experiments.sampling.Reference

/- A design experiment. No stored state or approval is accepted by the CLI.
   The continuation needs an equality about the exact proof history. -/
namespace ContinuationStudy
open Entalith.Search Entalith.Sampling

/-- Split a strict replay anywhere. A refusal in the prefix survives
    every suffix, even if an interactive controller could keep going. -/
theorem replayAppend {X : Type} (d : Space X) (limit : Limit) (s : State X)
    (prior rest : List Event) :
    run d limit s (prior ++ rest) =
      match run d limit s prior with
      | .ok mid => run d limit mid rest
      | .error why => .error why := by
  induction prior generalizing s with
  | nil => rfl
  | cons e es ih =>
    simp only [List.cons_append, run]
    split
    · rfl
    · apply ih

/-- Keep the reached state in the type. An existential alone would force
    the final answer check to discover the state again. -/
def EvidenceAt (i : Image) (q : Scene) (jobs : Schedule) (last : State World) : Prop :=
  Evidence i q jobs ∧ play q jobs = .ok last

theorem continueCover {image : Image} {scene : Scene} {jobs : Schedule}
    {mid last : State World} {rest : List Event} (ready : Ready image scene)
    (prior : play scene jobs = .ok mid)
    (next : run (scene.space jobs.screen) ⟨scene.epoch, jobs.budget⟩ mid rest = .ok last) :
    EvidenceAt image scene {jobs with events := jobs.events ++ rest} last := by
  have path : play scene {jobs with events := jobs.events ++ rest} = .ok last := by
    unfold play at prior ⊢
    rw [replayAppend, prior]
    exact next
  exact ⟨cover _ _ _ ready ⟨last,path⟩,path⟩

/-- Discharge the existing publication rule using the reached state. -/
theorem resolveAt {i : Image} {q : Scene} {jobs : Schedule}
    {last : State World} {answer : Answer} (checked : EvidenceAt i q jobs last)
    (idle : last.control.lease = none) (result : last.work.infer World.byte = some answer) :
    Contract i q answer := by
  apply resolve _ _ _ _ checked.1
  apply decide_eq_true_iff.mpr
  rw [response, checked.2]
  simp only [idle, Option.isSome_none, Bool.false_eq_true, ↓reduceIte, result]

/-- A finite side condition suitable for checking by reduction. -/
def sameOnWorlds (q : Scene) (b : Band) : Bool :=
  decide (b.lo ≤ b.hi ∧ b.hi ≤ 510) && q.worlds.all fun w =>
    decide (q.band.contains (rounded w.taps) = b.contains (rounded w.taps))

/-- Transfer a contract without requiring agreement at unobserved returns.
    The program, epoch and ordered worlds stay fixed. -/
theorem transferScene {i : Image} {q : Scene} {answer : Answer} (b : Band)
    (test : sameOnWorlds q b = true)
    (old : Contract i q answer) : Contract i {q with band := b} answer := by
  obtain ⟨ok,mod,m,link,holds⟩ := old
  obtain ⟨bounded,same⟩ := Bool.and_eq_true_iff.mp test
  have bounds := of_decide_eq_true bounded
  have valid : Admissible {q with band := b} := ⟨bounds.1,bounds.2,ok.2.2⟩
  refine ⟨valid,mod,m,link,?_⟩
  have eq : Feasible q mod.code m = Feasible {q with band := b} mod.code m := by
    funext w
    apply propext
    rw [refinement ok link w, refinement valid link w]
    apply and_congr_right
    intro hw
    have sameHit : q.band.contains (rounded w.taps) = b.contains (rounded w.taps) :=
      of_decide_eq_true (List.all_eq_true.mp same w hw)
    change q.band.contains (rounded w.taps) = true ↔ b.contains (rounded w.taps) = true
    rw [sameHit]
  rw [← eq]
  exact holds

open PairReference

set_option maxRecDepth 8192

def atPause : State World :=
  ⟨{credit := 3, paused := true, finished := 2, cancelled := 1}, ⟨[[twin,rival]],[a]⟩⟩

def atAnswer : State World :=
  ⟨{credit := 2, finished := 3, cancelled := 1}, ⟨[[twin]],[a]⟩⟩

def suffix : List Event :=
  [.resume 17, .take ⟨17,4,9,2⟩, .submit ⟨17,4,9,2⟩ (.narrow [2])]

/-- The prefix is an arbitrary variable. Neither the suffix computation
    nor the final answer test can evaluate its events. -/
theorem fromPause (events : List Event)
    (saved : play scene ⟨6,.symmetric,events⟩ = .ok atPause) :
    Contract image scene (.unique 0) :=
  resolveAt (continueCover (rest := suffix) (last := atAnswer) ready saved rfl) rfl rfl

/-- The reference reaches the exact checkpoint after seven events. -/
theorem reached : play scene ⟨6,.symmetric,paused⟩ = .ok atPause := rfl

theorem resumed : Contract image scene (.unique 0) := fromPause paused reached

/-- The same final state, including the same credit balance, can come
    from a successful schedule and one refused after a shared prefix. -/
theorem identicalState :
    let d := scene.space .symmetric
    let l : Limit := ⟨17, 6⟩
    let invalid := paused ++ (Event.resume 17 :: suffix)
    early = paused ++ suffix ∧
    drive d l (start d l) invalid = drive d l (start d l) early ∧
    response scene ⟨6, .symmetric, early⟩ = some (.unique 0) ∧
    play scene ⟨6, .symmetric, invalid⟩ = .error (.refused .running) :=
  ⟨rfl, rfl, rfl, rfl⟩

/-- A true external proposition does not validate an over-budget route. -/
theorem sameConclusion :
    Contract image scene (.unique 0) ∧
    play scene ⟨3, .symmetric, early⟩ = .error (.refused .exhausted) :=
  ⟨summarized, rfl⟩

/-- Different endpoints, same admissible even returns. -/
theorem wider : Contract image {scene with band := ⟨19,21⟩} (.unique 0) :=
  transferScene _ rfl resumed

/-- The bands need not agree at every even code. -/
theorem differsAt22 :
    scene.band.contains (2*11) = false ∧ Band.contains ⟨20,22⟩ (2*11) = true :=
  ⟨rfl,rfl⟩

/-- None of the three candidates can return 22. -/
theorem unusedReturn : Contract image {scene with band := ⟨20,22⟩} (.unique 0) :=
  transferScene _ rfl resumed

/-- Returning 24 is possible. Adding it admits a different byte. -/
theorem differentByte : ¬ Contract image {scene with band := ⟨20,24⟩} (.unique 0) := by
  rintro ⟨ok,mod,m,link,_,all⟩
  have possible := (refinement ok link rival).mpr
    ⟨List.mem_cons_of_mem _ (List.mem_cons_of_mem _ List.mem_cons_self),rfl⟩
  have bad : rival.byte = 0 := all rival possible trivial
  exact (by decide : rival.byte ≠ 0) bad

/-- Removing the sole even return destroys the existence premise. -/
theorem missing : ¬ Contract image {scene with band := ⟨19,19⟩} (.unique 0) := by
  rintro ⟨ok,mod,m,link,⟨w,hw⟩,_⟩
  have hit := ((refinement ok link w).mp hw).2
  change decide (19 ≤ rounded w.taps ∧ rounded w.taps ≤ 19) = true at hit
  have bounds : 19 ≤ rounded w.taps ∧ rounded w.taps ≤ 19 := of_decide_eq_true hit
  unfold rounded at bounds
  omega

end ContinuationStudy
