import library.search.Frontier

namespace Entalith.Search

inductive Event where
  | take (ticket : Ticket)
  | cancel (ticket : Ticket)
  | submit (ticket : Ticket) (work : Work)
  | pause (epoch : Nat)
  | resume (epoch : Nat)
  deriving Repr

def Event.signal : Event → Signal
  | .take t => .take t
  | .cancel t => .cancel t
  | .submit t _ => .finish t
  | .pause e => .pause e
  | .resume e => .resume e

structure State (X : Type) where
  control : Controller
  work : Frontier X
  deriving Repr

variable {X : Type}

def start (d : Space X) (l : Limit) : State X :=
  ⟨{credit := l.budget}, Frontier.start d.worlds⟩

private def update (d : Space X) (f : Frontier X) : Event → Except Failure (Frontier X)
  | .submit _ work => f.settle d work
  | _ => .ok f

/-- One atomic update. A bad work result cannot consume the lease. -/
def step (d : Space X) (l : Limit) (s : State X) (e : Event) : Except Failure (State X) :=
  match s.control.send l (s.work.front d) e.signal with
  | .error why => .error (.refused why)
  | .ok control =>
    match update d s.work e with
    | .error why => .error why
    | .ok work => .ok ⟨control, work⟩

/-- Interactive drivers retain their old state on a refusal. Proof replay
    below stops at the first refusal, even if a later command would succeed. -/
def attempt (d : Space X) (l : Limit) (s : State X) (e : Event) : Option Signal × State X :=
  match step d l s e with
  | .error _ => (none, s)
  | .ok next => (some e.signal, next)

def run (d : Space X) (l : Limit) (s : State X) : List Event → Except Failure (State X)
  | [] => .ok s
  | e :: es =>
    match step d l s e with
    | .error why => .error why
    | .ok next => run d l next es

structure Invariant (d : Space X) (l : Limit) (s : State X) : Prop where
  balance : Balanced l s.control
  attached : ∀ t, s.control.lease = some t → s.work.front d = some t.subject
  covers : Frontier.Covers d s.work

theorem beginSearch (d : Space X) (l : Limit) : Invariant d l (start d l) :=
  ⟨initial l, by intro _ eq; contradiction, Frontier.initial d⟩

variable {d : Space X} {l : Limit} {s next : State X} {e : Event}

/-- One simulation step is witnessed by the abstraction of the *new* state.
    The abstract slot must stay attached to the outstanding region. -/
def Matches (d : Space X) (l : Limit) (s : State X) (a : Option Signal) (next : State X) :=
  Ledger.Step l (s.work.front d) (view l s.control) a (view l next.control) ∧ Invariant d l next

private theorem attached {front : Option Nat} {b c : Ledger} {a : Signal}
    (prior : ∀ t, b.live = some t → front = some t.subject)
    (transition : Ledger.Step l front b (some a) c) :
    ∀ t, c.live = some t → front = some t.subject := by
  cases transition with
  | take t _ subject =>
    intro u eq
    cases Option.some.inj eq
    exact subject
  | cancel | finish => intro _ eq; contradiction
  | pause | resume => exact prior

private theorem simulated (sound : d.Sound) (prior : Invariant d l s)
    (ok : step d l s e = .ok next) : Matches d l s (some e.signal) next := by
  unfold step at ok
  split at ok <;> try contradiction
  rename_i c sent
  split at ok <;> try contradiction
  rename_i f done
  cases ok
  obtain ⟨bound,transition⟩ := simulate prior.balance.1 sent
  refine ⟨transition, ⟨bound, transition.safe prior.balance.2⟩, ?_, ?_⟩
  · have held := attached prior.attached transition
    cases e <;> simp only [update] at done
    case submit t w =>
      intro u eq
      have h : c.lease = none := (Ledger.Step.finished (t := t) transition).2
      exact False.elim (by cases h.symm.trans eq)
    all_goals cases done; exact held
  · cases e <;> simp only [update] at done
    case submit => exact Frontier.preserve sound prior.covers done
    all_goals cases done; exact prior.covers

theorem simulation (sound : d.Sound) (prior : Invariant d l s) (event : Event) :
    Matches d l s (attempt d l s event).1 (attempt d l s event).2 := by
  unfold attempt
  split
  · exact ⟨.idle, prior⟩
  · exact simulated sound prior (by assumption)

/-- Every successful prefix of a proof schedule has the same safety guarantee
    as the interactive controller. -/
theorem preserved (sound : d.Sound) (prior : Invariant d l s) {events : List Event}
    (ok : run d l s events = .ok next) : Invariant d l next := by
  induction events generalizing s with
  | nil => cases ok; exact prior
  | cons event es ih =>
    simp only [run] at ok
    split at ok <;> try contradiction
    rename_i state sent
    have result := simulation sound prior event
    simp only [attempt, sent] at result
    exact ih result.2 ok

def drive (d : Space X) (l : Limit) (s : State X) (events : List Event) : State X :=
  events.foldl (fun st e => (attempt d l st e).2) s

theorem history (sound : d.Sound) (prior : Invariant d l s) (events : List Event) :
    Invariant d l (drive d l s events) ∧
    ∀ t, (view l s.control).Retired t → (view l (drive d l s events).control).Retired t := by
  induction events generalizing s with
  | nil => exact ⟨prior, fun _ old => old⟩
  | cons event es ih =>
    obtain ⟨transition,inv⟩ := simulation sound prior event
    obtain ⟨safety,stable⟩ := ih inv
    exact ⟨safety, fun t old => stable t (transition.retired old)⟩

/-- A late result cannot survive cancellation, including after a new lease
    of the very same region by the same owner and arbitrarily many retries. -/
theorem cancelled (sound : d.Sound) (prior : Invariant d l s) {t : Ticket}
    (ok : step d l s (.cancel t) = .ok next) (events : List Event) (work : Work) :
    ∀ last, step d l (drive d l next events) (.submit t work) ≠ .ok last := by
  obtain ⟨transition,after⟩ := simulated sound prior ok
  have gone := Ledger.Step.cancelled (t := t) transition prior.balance.2
  obtain ⟨inv,still⟩ := history sound after events
  intro last finished
  have committed := (simulated sound inv finished).1
  exact (still t gone).2 (Ledger.Step.finished (t := t) committed).1

end Entalith.Search
