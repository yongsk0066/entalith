namespace Entalith.Search

structure Limit where
  epoch : Nat
  budget : Nat
  deriving BEq

/-- Generation numbers start at one and are never refunded. The subject is
    the first world of the reserved region. -/
structure Ticket where
  epoch : Nat
  serial : Nat
  owner : Nat
  subject : Nat
  deriving DecidableEq, Repr

inductive Signal where
  | take (t : Ticket)
  | cancel (t : Ticket)
  | finish (t : Ticket)
  | pause (epoch : Nat)
  | resume (epoch : Nat)
  deriving Repr

inductive Denial where
  | stale | occupied | stopped | empty | wrongSubject | exhausted | wrongSerial
  | unowned | wrongTicket | running
  deriving Repr

/-- Executable controller. One region may be borrowed at a time. The
    controller debits a credit as soon as a lease is granted. -/
structure Controller where
  credit : Nat
  lease : Option Ticket := none
  paused : Bool := false
  finished : Nat := 0
  cancelled : Nat := 0
  deriving Repr

namespace Controller

private def release (l : Limit) (c : Controller) (t : Ticket)
    (next : Controller) : Except Denial Controller :=
  if t.epoch ≠ l.epoch then .error .stale
  else if c.lease = none then .error .unowned
  else if c.lease ≠ some t then .error .wrongTicket
  else .ok {next with lease := none}

def send (l : Limit) (front : Option Nat) (c : Controller) : Signal → Except Denial Controller
  | .take t =>
    if t.epoch ≠ l.epoch then .error .stale
    else if c.paused then .error .stopped
    else if c.lease ≠ none then .error .occupied
    else if front = none then .error .empty
    else if front ≠ some t.subject then .error .wrongSubject
    else if c.credit = 0 then .error .exhausted
    else if t.serial ≠ l.budget - c.credit + 1 then .error .wrongSerial
    else .ok {c with credit := c.credit - 1, lease := some t}
  | .cancel t => release l c t {c with cancelled := c.cancelled + 1}
  | .finish t => release l c t {c with finished := c.finished + 1}
  | .pause e =>
    if e ≠ l.epoch then .error .stale
    else if c.lease ≠ none then .error .occupied
    else if c.paused then .error .stopped
    else .ok {c with paused := true}
  | .resume e =>
    if e ≠ l.epoch then .error .stale
    else if !c.paused then .error .running
    else .ok {c with paused := false}

end Controller

/-- The specification counts issued tickets upwards. It has no representation
    of a credit balance and never runs the implementation to recognize a step. -/
structure Ledger where
  issued : Nat
  live : Option Ticket
  stopped : Bool
  completed : Nat
  aborted : Nat

namespace Ledger

def load (s : Ledger) : Nat := if s.live.isSome then 1 else 0

structure Safe (l : Limit) (s : Ledger) : Prop where
  bounded : s.issued ≤ l.budget
  accounted : s.issued = s.completed + s.aborted + s.load
  current : ∀ t, s.live = some t →
    t.epoch = l.epoch ∧ t.serial = s.issued ∧ s.stopped = false

/-- The work queue supplies the eligible subject. A failed operation may
    stutter. Only a successful action can close a ticket. -/
inductive Step (l : Limit) (front : Option Nat) (s : Ledger) : Option Signal → Ledger → Prop
  | idle : Step l front s none s
  | take (t : Ticket) : t.epoch = l.epoch → front = some t.subject →
      s.stopped = false → s.live = none → s.issued < l.budget → t.serial = s.issued + 1 →
      Step l front s (some (.take t)) {s with issued := s.issued + 1, live := some t}
  | cancel (t : Ticket) : s.live = some t →
      Step l front s (some (.cancel t)) {s with live := none, aborted := s.aborted + 1}
  | finish (t : Ticket) : s.live = some t →
      Step l front s (some (.finish t)) {s with live := none, completed := s.completed + 1}
  | pause (e : Nat) : e = l.epoch → s.live = none → s.stopped = false →
      Step l front s (some (.pause e)) {s with stopped := true}
  | resume (e : Nat) : e = l.epoch → s.stopped = true →
      Step l front s (some (.resume e)) {s with stopped := false}

variable {l : Limit} {front : Option Nat} {s next : Ledger} {event : Option Signal}

theorem Step.monotone (h : Step l front s event next) : s.issued ≤ next.issued := by
  cases h <;> simp

theorem Step.safe (h : Step l front s event next) (ok : Safe l s) : Safe l next := by
  have count := ok.accounted
  cases h with
  | idle => exact ok
  | take t epoch _ running idle enough fresh =>
    refine ⟨enough, ?_, ?_⟩
    · simp [load, idle] at count ⊢
      exact count
    · intro other eq
      cases Option.some.inj eq
      exact ⟨epoch, fresh, running⟩
  | cancel t owns =>
    refine ⟨ok.bounded, ?_, by intro _ eq; contradiction⟩
    simp [load, owns, Nat.add_assoc] at count ⊢
    exact count
  | finish t owns =>
    refine ⟨ok.bounded, ?_, by intro _ eq; contradiction⟩
    simp [load, owns] at count ⊢
    omega
  | pause e _ idle _ =>
    refine ⟨ok.bounded, ok.accounted, ?_⟩
    intro t eq
    change s.live = some t at eq
    rw [idle] at eq
    contradiction
  | resume =>
    refine ⟨ok.bounded, ok.accounted, ?_⟩
    intro t eq
    have live := ok.current t eq
    exact ⟨live.1, live.2.1, rfl⟩

theorem Step.finished {t : Ticket} (h : Step l front s (some (.finish t)) next) :
    s.live = some t ∧ next.live = none := by
  cases h
  exact ⟨by assumption, rfl⟩

def Retired (s : Ledger) (t : Ticket) := t.serial ≤ s.issued ∧ s.live ≠ some t

theorem Step.retired {t : Ticket} (h : Step l front s event next) (old : Retired s t) :
    Retired next t := by
  refine ⟨Nat.le_trans old.1 h.monotone, ?_⟩
  cases h with
  | idle | pause | resume => exact old.2
  | cancel | finish => intro eq; contradiction
  | take new _ _ _ _ _ fresh =>
    intro eq
    cases Option.some.inj eq
    exact Nat.not_succ_le_self _ (fresh ▸ old.1)

theorem Step.cancelled {t : Ticket} (h : Step l front s (some (.cancel t)) next)
    (ok : Safe l s) : Retired next t := by
  cases h with
  | cancel _ live =>
    exact ⟨Nat.le_of_eq (ok.current t live).2.1, by intro eq; contradiction⟩

end Ledger

def view (l : Limit) (c : Controller) : Ledger :=
  ⟨l.budget - c.credit, c.lease, c.paused, c.finished, c.cancelled⟩

/-- In addition to abstract safety, subtraction cannot hide excess credit. -/
def Balanced (l : Limit) (c : Controller) : Prop :=
  c.credit ≤ l.budget ∧ Ledger.Safe l (view l c)

theorem initial (l : Limit) : Balanced l {credit := l.budget} := by
  refine ⟨Nat.le_refl _, Nat.sub_le _ _, ?_, by intro _ eq; contradiction⟩
  simp [view, Ledger.load]

theorem guard_ok {α β : Type} {p : Prop} [Decidable p]
    {e : α} {r : Except α β} {x : β} :
    (if p then .error e else r) = .ok x ↔ ¬p ∧ r = .ok x := by
  split <;> simp [*]

/-- Every committed controller operation has a corresponding ledger step.
    The bound on credit is the only representation precondition. -/
theorem simulate {l : Limit} {front : Option Nat} {c next : Controller} {e : Signal}
    (credit : c.credit ≤ l.budget) (ok : Controller.send l front c e = .ok next) :
    next.credit ≤ l.budget ∧ Ledger.Step l front (view l c) (some e) (view l next) := by
  cases e <;> simp only [Controller.send, Controller.release, guard_ok, ne_eq,
    Decidable.not_not, Bool.not_eq_true', Bool.not_eq_true, Bool.not_eq_false, Except.ok.injEq] at ok
  case take t =>
    obtain ⟨epoch, running, idle, _, subject, left, fresh, rfl⟩ := ok
    have plus : l.budget - (c.credit - 1) = l.budget - c.credit + 1 := by omega
    refine ⟨Nat.le_trans (Nat.sub_le ..) credit, ?_⟩
    simp only [view, plus]
    exact .take t epoch subject running idle (by simp; omega) fresh
  case cancel t =>
    obtain ⟨_, _, owns, rfl⟩ := ok
    exact ⟨credit, .cancel t owns⟩
  case finish t =>
    obtain ⟨_, _, owns, rfl⟩ := ok
    exact ⟨credit, .finish t owns⟩
  case pause e =>
    obtain ⟨epoch, idle, running, rfl⟩ := ok
    exact ⟨credit, .pause e epoch idle running⟩
  case resume e =>
    obtain ⟨epoch, stopped, rfl⟩ := ok
    exact ⟨credit, .resume e epoch stopped⟩

end Entalith.Search
