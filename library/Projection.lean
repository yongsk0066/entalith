import Entalith

/- Shared by the recovery and sensor examples. No application imports. -/
namespace Entalith.Projection
open Core

variable {X Y : Type}

def ExistsIn (s : X → Prop) : Prop := ∃ x, s x

def agreement (s : X → Prop) (observe : X → Y) (answer : Y) : Claim X :=
  ⟨s, fun _ => True, fun x => observe x = answer⟩

def Unique (s : X → Prop) (observe : X → Y) (answer : Y) : Prop :=
  ExistsIn s ∧ Holds (agreement s observe answer)

def Conflict (s : X → Prop) (observe : X → Y) : Prop :=
  ∃ x y, s x ∧ s y ∧ observe x ≠ observe y

theorem Conflict.excludes {s : X → Prop} {observe : X → Y} (h : Conflict s observe)
    (answer : Y) : ¬ Unique s observe answer := by
  obtain ⟨x, y, hx, hy, diff⟩ := h
  exact fun u => diff ((u.2 x hx trivial).trans (u.2 y hy trivial).symm)

variable {s lower upper a b : X → Prop} {observe : X → Y} {answer : Y}

/-- A realized lower witness proves existence. An inhabitant of the outer set
    alone would not suffice. -/
def realize (lift : ∀ x, lower x → s x) : Rule (ExistsIn s) :=
  ⟨ExistsIn lower, fun ⟨x, h⟩ => ⟨x, lift x h⟩⟩

def narrow (observe : X → Y) (answer : Y)
    (cover : ∀ x, s x → upper x) : Rule (Holds (agreement s observe answer)) :=
  ⟨Holds (agreement upper observe answer),
   fun h => h.restrict s cover⟩

def split (observe : X → Y) (answer : Y)
    (cover : ∀ x, upper x → a x ∨ b x) : Rule (Holds (agreement upper observe answer)) :=
  ⟨Holds (agreement a observe answer) ∧ Holds (agreement b observe answer),
   fun h x hx ht => (cover x hx).elim (fun ha => h.1 x ha ht) (fun hb => h.2 x hb ht)⟩

theorem covered (lift : ∀ x, lower x → s x) (cover : ∀ x, s x → upper x)
    (partition : ∀ x, upper x → a x ∨ b x) (seen : ExistsIn lower)
    (left : Holds (agreement a observe answer)) (right : Holds (agreement b observe answer)) :
    Unique s observe answer :=
  ((realize lift).both ((narrow observe answer cover).thenUse
    (split observe answer partition))).rebuild ⟨seen, left, right⟩

theorem exclusion [DecidableEq Y] (seen : ExistsIn s)
    (noRival : ¬ ∃ x, s x ∧ observe x ≠ answer) : Unique s observe answer := by
  refine ⟨seen, fun x hx _ => ?_⟩
  by_cases eq : observe x = answer
  · exact eq
  · exact False.elim (noRival ⟨x, hx, eq⟩)

end Entalith.Projection
