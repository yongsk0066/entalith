import library.sampling.Program
import library.search.Machine
import library.search.Decision

namespace Entalith.Sampling
open Wasm Search

structure World where
  epoch : Nat
  id : Nat
  taps : Taps
  byte : Nat
  deriving BEq

structure Scene where
  epoch : Nat
  band : Band
  worlds : List World
  deriving BEq

def Scene.exact (q : Scene) : Space World where
  worlds := q.worlds
  key := World.id
  result := fun w => rounded w.taps
  accepts := q.band.contains
  screen := fun _ => true
  output := World.byte

def Scene.space (q : Scene) (s : Screen) : Space World :=
  {q.exact with screen := fun w => possible s q.band w.taps}

/-- A duplicate ID could otherwise identify two different jobs. Every row
    must be calibrated, including a candidate eliminated by a summary. -/
def Admissible (q : Scene) : Prop :=
  q.band.lo ≤ q.band.hi ∧ q.band.hi ≤ 510 ∧ q.worlds ≠ [] ∧
  (q.worlds.map World.id).Nodup ∧
  ∀ w, w ∈ q.worlds → w.epoch = q.epoch ∧ w.byte ≤ 255 ∧ Calibrated w.taps

def Feasible (q : Scene) (code : Code) (m : Memory) (w : World) : Prop :=
  w ∈ q.worlds ∧ w.epoch = q.epoch ∧ Observed code m q.band w.taps

/-- The external statement names the image and observation. The derivation's
    choice of algorithm, allocation of credits and job order are separate. -/
def Contract (i : Image) (q : Scene) (a : Answer) : Prop :=
  Admissible q ∧ ∃ mod m, Linked i mod m ∧ Holds World.byte a (Feasible q mod.code m)

def Ready (i : Image) (q : Scene) : Prop :=
  Admissible q ∧ ∃ mod m, Linked i mod m

def accepts (i : Image) (q : Scene) : Bool :=
  installed i && decide (q.band.lo ≤ q.band.hi ∧ q.band.hi ≤ 510) && !q.worlds.isEmpty &&
  decide (q.worlds.map World.id).Nodup && q.worlds.all (fun w =>
    decide (w.epoch = q.epoch ∧ w.byte ≤ 255) && valid w.taps)

theorem calibrate (i : Image) (q : Scene) (ok : accepts i q = true) : Ready i q := by
  simp only [accepts, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨⟨⟨image,lo,hi⟩,pop⟩,distinct⟩,all⟩ := ok
  refine ⟨⟨lo,hi,?_,distinct,?_⟩,link i image⟩
  · intro empty
    rw [empty] at pop
    contradiction
  · intro w h
    obtain ⟨row,validTaps⟩ := Bool.and_eq_true_iff.mp (List.all_eq_true.mp all w h)
    obtain ⟨same,bounded⟩ := of_decide_eq_true row
    exact ⟨same,bounded,(valid_iff w.taps).mp validTaps⟩

theorem screening {q : Scene} (s : Screen) (ok : Admissible q) : (q.space s).Sound :=
  fun w hw => covers s q.band w.taps (ok.2.2.2.2 w hw.1).2.2 hw.2

/-- This is the two-way link. Screening alone only gives an upper bound.
    The forward direction uses uniqueness of actual unbudgeted executions. -/
theorem refinement {i : Image} {q : Scene} {mod : Module} {m : Memory}
    (ok : Admissible q) (binary : Linked i mod m) :
    ∀ w, Feasible q mod.code m w ↔ q.exact.Feasible w := by
  intro w
  constructor
  · rintro ⟨mem,_,obs⟩
    have row := ok.2.2.2.2 w mem
    exact ⟨mem,(observed_iff binary.2.2 m q.band w.taps row.2.2).mp obs⟩
  · rintro ⟨mem,hit⟩
    have row := ok.2.2.2.2 w mem
    exact ⟨mem,row.1,(observed_iff binary.2.2 m q.band w.taps row.2.2).mpr hit⟩

/-- The credit limit is fixed by the reviewer. The choice of a sound
    bound and the ordered job submissions are evidence. -/
structure Schedule where
  budget : Nat
  screen : Screen
  events : List Event

def play (q : Scene) (jobs : Schedule) : Except Failure (State World) :=
  let l : Limit := ⟨q.epoch, jobs.budget⟩
  let d := q.space jobs.screen
  run d l (start d l) jobs.events

def Recorded (q : Scene) (jobs : Schedule) : Prop :=
  ∃ s, play q jobs = .ok s

def submitted (q : Scene) (jobs : Schedule) : Bool :=
  match play q jobs with
  | .ok _ => true
  | .error _ => false

theorem dispatch (q : Scene) (jobs : Schedule)
    (ok : submitted q jobs = true) : Recorded q jobs := by
  unfold submitted at ok
  split at ok <;> try contradiction
  exact ⟨_,by assumption⟩

def Evidence (i : Image) (q : Scene) (jobs : Schedule) : Prop :=
  Admissible q ∧ ∃ mod m s, Linked i mod m ∧ play q jobs = .ok s ∧
    Invariant (q.space jobs.screen) ⟨q.epoch,jobs.budget⟩ s ∧
    (∀ w, s.work.lower w → Feasible q mod.code m w) ∧
    ∀ w, Feasible q mod.code m w → s.work.outer w

theorem cover (i : Image) (q : Scene) (jobs : Schedule)
    (ready : Ready i q) (recorded : Recorded q jobs) : Evidence i q jobs := by
  obtain ⟨ok,mod,m,binary⟩ := ready
  obtain ⟨s,path⟩ := recorded
  have bridge := refinement ok binary
  have inv := preserved (screening jobs.screen ok) (beginSearch (q.space jobs.screen) ⟨q.epoch,jobs.budget⟩) path
  exact ⟨ok,mod,m,s,binary,path,inv,fun w h => (bridge w).mpr (inv.covers.lower w h),
    fun w h => inv.covers.upper w ((bridge w).mp h)⟩

/-- Publication waits for outstanding leases. Work can remain in the queue. -/
def response (q : Scene) (jobs : Schedule) : Option Answer :=
  match play q jobs with
  | .ok s => if s.control.lease.isSome then none else s.work.infer World.byte
  | .error _ => none

/-- Check for a refutation even if the interval cannot yet identify
    a single answer. The approval test still requires a positive match. -/
def decisive (q : Scene) (jobs : Schedule) (a : Answer) : Bool :=
  match play q jobs with
  | .ok s => s.control.lease.isNone && s.work.settled World.byte a
  | .error _ => false

def matchesAnswer (q : Scene) (jobs : Schedule) (a : Answer) : Bool :=
  decide (response q jobs = some a)

theorem resolve (i : Image) (q : Scene) (jobs : Schedule) (a : Answer)
    (evidence : Evidence i q jobs) (ok : matchesAnswer q jobs a = true) :
    Contract i q a := by
  obtain ⟨validScene,mod,m,s,binary,path,_,lower,upper⟩ := evidence
  refine ⟨validScene,mod,m,binary,?_⟩
  have eq : response q jobs = some a := of_decide_eq_true ok
  simp only [response, path] at eq
  split at eq <;> try contradiction
  exact Frontier.sound eq _ lower upper

/-- A failure at the final match, after coverage and settlement, really
    excludes the requested proposition. This does not apply to a failed
    calibration, an invalid history or an outstanding reservation. -/
theorem refuted {i : Image} {q : Scene} {jobs : Schedule} {a : Answer}
    (evidence : Evidence i q jobs) (done : decisive q jobs a = true)
    (mismatch : matchesAnswer q jobs a = false) : ¬ Contract i q a := by
  obtain ⟨_,_,_,s,_,path,inv,_⟩ := evidence
  simp only [decisive, path, Bool.and_eq_true, Option.isNone_iff_eq_none] at done
  simp only [matchesAnswer, response, path, done.1, Option.isSome_none,
    Bool.false_eq_true, ↓reduceIte, decide_eq_false_iff_not] at mismatch
  have no : s.work.permits World.byte a = false := by
    simpa only [Frontier.settled, mismatch, decide_false, Bool.false_or, Bool.not_eq_true'] using done.2
  -- Even if the claimed contract supplies its own link, every linked
  -- execution has the same exact membership test.
  rintro ⟨ok,mod,m,binary,yes⟩
  have bridge := refinement ok binary
  exact Frontier.refutes_iff.mp no _ (fun w h => (bridge w).mpr (inv.covers.lower w h))
    (fun w h => inv.covers.upper w ((bridge w).mp h)) yes

def excludes (q : Scene) (a : Answer) : Bool := q.exact.direct a

theorem exclude (i : Image) (q : Scene) (a : Answer)
    (ready : Ready i q) (ok : excludes q a = true) : Contract i q a := by
  obtain ⟨validScene,mod,m,binary⟩ := ready
  exact ⟨validScene,mod,m,binary,Space.exclusion (refinement validScene binary) ok⟩

end Entalith.Sampling
