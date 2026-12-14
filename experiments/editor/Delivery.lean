import Init

/- This model starts at the delivery boundary. Context equality abstracts
   byte capture, the current open document and a live worker. It assumes
   that an invalidation is issued when any of those observations changes. -/
namespace Entalith.Delivery

inductive Command where
  | check | verify | audit
  deriving DecidableEq

inductive Outcome where
  | typed | accepted | audited | rejected | pending | invalid
  deriving DecidableEq

structure Context where
  uri : String
  opened : Nat
  version : Nat
  worker : Nat
  request : String
  command : Command
  inputs : String
  deriving DecidableEq

structure Ticket where
  serial : Nat
  context : Context
  deriving DecidableEq

structure Receipt where
  ticket : Ticket
  outcome : Outcome
  deriving DecidableEq

structure Ledger where
  serial : Nat
  active : Option Context
  shown : Option Receipt

inductive Event where
  | begin (c : Context)
  | invalidate
  | deliver (ticket : Ticket) (observed : Context) (result : Outcome)

def agrees (cmd : Command) : Outcome → Bool
  | .typed => decide (cmd = .check)
  | .accepted => decide (cmd = .verify)
  | .audited => decide (cmd = .audit)
  | _ => true

def eligible (s : Ledger) (t : Ticket) (c : Context) (o : Outcome) : Bool :=
  decide (s.serial = t.serial ∧ s.active = some t.context ∧ t.context = c ∧ s.shown = none)
    && agrees c.command o

def step (s : Ledger) : Event → Ledger
  | .begin c => ⟨s.serial + 1, some c, none⟩
  | .invalidate => ⟨s.serial + 1, none, none⟩
  | .deliver t c o =>
    if eligible s t c o then {s with shown := some ⟨t, o⟩} else s

def run (s : Ledger) (events : List Event) := events.foldl step s

def Valid (s : Ledger) : Prop :=
  ∀ r, s.shown = some r → s.serial = r.ticket.serial ∧ s.active = some r.ticket.context
    ∧ agrees r.ticket.context.command r.outcome = true

theorem preserves (s : Ledger) (e : Event) (h : Valid s) : Valid (step s e) := by
  cases e with
  | begin | invalidate => simp [Valid, step]
  | deliver t c o =>
    simp only [step]
    split
    · rename_i ok
      simp only [eligible, Bool.and_eq_true, decide_eq_true_eq] at ok
      obtain ⟨⟨hs, ha, hc, _⟩, hm⟩ := ok
      intro r hr
      have eq : (⟨t, o⟩ : Receipt) = r := Option.some.inj hr
      subst r
      exact ⟨hs, ha, hc.symm ▸ hm⟩
    · exact h

theorem invariant (events : List Event) (s : Ledger) (h : Valid s) :
    Valid (run s events) ∧ s.serial ≤ (run s events).serial := by
  induction events generalizing s with
  | nil => exact ⟨h, Nat.le_refl _⟩
  | cons e rest ih =>
    have inc : s.serial ≤ (step s e).serial := by
      cases e with
      | begin | invalidate => exact Nat.le_succ _
      | deliver => simp only [step]; split <;> exact Nat.le_refl _
    obtain ⟨ok, bound⟩ := ih (step s e) (preserves s e h)
    exact ⟨ok, Nat.le_trans inc bound⟩

/-- Neither resubmission of identical bytes nor an arbitrarily delayed
    result can display an earlier ticket after cancellation or an edit. -/
theorem noRevival (s : Ledger) (old : Ticket) (h : old.serial ≤ s.serial)
    (events : List Event) (result : Outcome) :
    (run (step s .invalidate) events).shown ≠ some ⟨old, result⟩ := by
  obtain ⟨valid, bound⟩ := invariant events (step s .invalidate) (by simp [Valid, step])
  intro shown
  have eq := (valid _ shown).1
  have lt : old.serial < (run (step s .invalidate) events).serial :=
    Nat.le_trans (Nat.succ_le_succ h) bound
  exact Nat.ne_of_lt lt eq.symm

theorem scope (events : List Event) (r : Receipt)
    (h : (run ⟨0, none, none⟩ events).shown = some r) :
    (r.outcome = .accepted → r.ticket.context.command = .verify) ∧
    (r.outcome = .audited → r.ticket.context.command = .audit) ∧
    (r.outcome = .typed → r.ticket.context.command = .check) := by
  have good := ((invariant events ⟨0, none, none⟩ (by simp [Valid])).1 r h).2.2
  refine ⟨?_, ?_, ?_⟩ <;> intro eq <;> simpa [eq, agrees] using good

theorem changed (s : Ledger) (t : Ticket) (c : Context) (o : Outcome)
    (h : t.context ≠ c) : step s (.deliver t c o) = s := by
  simp [step, eligible, h]

theorem oneShot (s : Ledger) (r : Receipt) (h : s.shown = some r)
    (t : Ticket) (c : Context) (o : Outcome) : step s (.deliver t c o) = s := by
  simp [step, eligible, h]

theorem delivers (s : Ledger) (c : Context) (o : Outcome) (h : agrees c.command o = true) :
    let t := Ticket.mk (s.serial + 1) c
    (step (step s (.begin c)) (.deliver t c o)).shown = some ⟨t, o⟩ := by
  simp [step, eligible, h]

end Entalith.Delivery
