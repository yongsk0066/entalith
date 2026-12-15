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

def Scene.space (q : Scene) : Space World where
  worlds := q.worlds
  key := World.id
  result := fun w => rounded w.taps
  accepts := q.band.contains
  screen := fun w => possible q.band w.taps
  output := World.byte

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

theorem screening {q : Scene} (ok : Admissible q) : q.space.Sound :=
  fun w hw => covers q.band w.taps (ok.2.2.2.2 w hw.1).2.2 hw.2

/-- This is the two-way link. Screening alone only gives an upper bound.
    The forward direction uses uniqueness of actual unbudgeted executions. -/
theorem refinement {i : Image} {q : Scene} {mod : Module} {m : Memory}
    (ok : Admissible q) (binary : Linked i mod m) :
    ∀ w, Feasible q mod.code m w ↔ q.space.Feasible w := by
  intro w
  constructor
  · rintro ⟨mem,_,obs⟩
    have row := ok.2.2.2.2 w mem
    exact ⟨mem,(observed_iff binary.2.2 m q.band w.taps row.2.2).mp obs⟩
  · rintro ⟨mem,hit⟩
    have row := ok.2.2.2.2 w mem
    exact ⟨mem,row.1,(observed_iff binary.2.2 m q.band w.taps row.2.2).mpr hit⟩

def play (q : Scene) (budget : Nat) (es : List Event) : Except Failure (State World) :=
  let l : Limit := ⟨q.epoch, budget⟩
  run q.space l (start q.space l) es

def Recorded (q : Scene) (budget : Nat) (es : List Event) : Prop :=
  ∃ s, play q budget es = .ok s

def submitted (q : Scene) (budget : Nat) (es : List Event) : Bool :=
  match play q budget es with
  | .ok _ => true
  | .error _ => false

theorem dispatch (q : Scene) (budget : Nat) (es : List Event)
    (ok : submitted q budget es = true) : Recorded q budget es := by
  unfold submitted at ok
  split at ok <;> try contradiction
  exact ⟨_,by assumption⟩

def Evidence (i : Image) (q : Scene) (budget : Nat) (es : List Event) : Prop :=
  Admissible q ∧ ∃ mod m s, Linked i mod m ∧ play q budget es = .ok s ∧
    Invariant q.space ⟨q.epoch,budget⟩ s ∧
    (∀ w, s.work.lower w → Feasible q mod.code m w) ∧
    ∀ w, Feasible q mod.code m w → s.work.outer w

theorem cover (i : Image) (q : Scene) (budget : Nat) (es : List Event)
    (ready : Ready i q) (jobs : Recorded q budget es) : Evidence i q budget es := by
  obtain ⟨ok,mod,m,binary⟩ := ready
  obtain ⟨s,path⟩ := jobs
  have bridge := refinement ok binary
  have inv := preserved (screening ok) (beginSearch q.space ⟨q.epoch,budget⟩) path
  exact ⟨ok,mod,m,s,binary,path,inv,fun w h => (bridge w).mpr (inv.covers.lower w h),
    fun w h => inv.covers.upper w ((bridge w).mp h)⟩

/-- Publication waits for outstanding leases. Work can remain in the queue. -/
def response (q : Scene) (budget : Nat) (es : List Event) : Option Answer :=
  match play q budget es with
  | .ok s => if s.control.lease.isSome then none else s.work.infer World.byte
  | .error _ => none

def decisive (q : Scene) (budget : Nat) (es : List Event) : Bool :=
  (response q budget es).isSome

def matchesAnswer (q : Scene) (budget : Nat) (es : List Event) (a : Answer) : Bool :=
  decide (response q budget es = some a)

theorem resolve (i : Image) (q : Scene) (budget : Nat) (es : List Event) (a : Answer)
    (evidence : Evidence i q budget es) (ok : matchesAnswer q budget es a = true) :
    Contract i q a := by
  obtain ⟨validScene,mod,m,s,binary,path,_,lower,upper⟩ := evidence
  refine ⟨validScene,mod,m,binary,?_⟩
  have eq : response q budget es = some a := of_decide_eq_true ok
  simp only [response, path] at eq
  split at eq <;> try contradiction
  exact Frontier.sound eq _ lower upper

def excludes (q : Scene) (a : Answer) : Bool := q.space.direct a

theorem exclude (i : Image) (q : Scene) (a : Answer)
    (ready : Ready i q) (ok : excludes q a = true) : Contract i q a := by
  obtain ⟨validScene,mod,m,binary⟩ := ready
  exact ⟨validScene,mod,m,binary,Space.exclusion (refinement validScene binary) ok⟩

end Entalith.Sampling
