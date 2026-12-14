import Entalith.Core.Claim

namespace Entalith.Protocol
open Core

universe u

structure Model (State Event : Type u) where
  initial : State → Bool
  step : State → Event → State
  safe : State → Bool

variable {S E : Type u}

inductive Reachable (m : Model S E) : S → Prop
  | initial {s : S} : m.initial s = true → Reachable m s
  | next {s : S} : Reachable m s → (e : E) → Reachable m (m.step s e)

theorem Reachable.run {m : Model S E} {s : S} (h : Reachable m s) (events : List E) :
    Reachable m (events.foldl m.step s) := by
  induction events generalizing s with
  | nil => exact h
  | cons e rest ih => exact ih (h.next e)

/-- Coverage is a proof obligation. Duplicates cost work but cannot skip a case. -/
structure Cover (X : Type u) where
  values : List X
  complete : ∀ x, x ∈ values

structure Evidence (State Event : Type u) where
  states : Cover State
  events : Cover Event
  inv : State → Bool

def Initial (m : Model S E) (w : Evidence S E) : Prop :=
  w.states.values.all (fun s => !m.initial s || w.inv s) = true

def Closed (m : Model S E) (w : Evidence S E) : Prop :=
  w.states.values.all (fun s =>
    !w.inv s || w.events.values.all (fun e => w.inv (m.step s e))) = true

def Adequate (m : Model S E) (w : Evidence S E) : Prop :=
  w.states.values.all (fun s => !w.inv s || m.safe s) = true

/-- Independent of the proposed invariant and its enumeration. -/
def Always (m : Model S E) : Prop := ∀ s, Reachable m s → m.safe s = true

private theorem extract {a b : Bool} (test : (!a || b) = true) (h : a = true) : b = true := by
  rw [h] at test
  exact test

theorem induction (m : Model S E) (w : Evidence S E)
    (initial : Initial m w) (closed : Closed m w) :
    Holds (⟨Reachable m, fun _ => True, fun s => w.inv s = true⟩ : Claim S) := by
  intro s path _
  induction path with
  | @initial s h =>
    exact extract (List.all_eq_true.mp initial s (w.states.complete s)) h
  | @next s _ e ih =>
    have h := extract (List.all_eq_true.mp closed s (w.states.complete s)) (ih trivial)
    exact List.all_eq_true.mp h e (w.events.complete e)

/-- Instantiate the three checks, then discharge the safety rule's invariant
    assumption using induction over paths of arbitrary finite length. -/
theorem sound (State Event : Type u) (m : Model State Event) (w : Evidence State Event)
    (initial : Initial m w) (closed : Closed m w) (adequate : Adequate m w) : Always m := by
  let final : Claim State := ⟨fun _ => True, fun s => w.inv s = true, fun s => m.safe s = true⟩
  have step : Holds final :=
    fun s _ h => extract (List.all_eq_true.mp adequate s (w.states.complete s)) h
  have result := (induction m w initial closed).discharge step
    (fun _ _ => trivial) (fun _ _ h => h)
  exact fun s path => result s path trivial

end Entalith.Protocol
