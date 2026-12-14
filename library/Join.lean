import Entalith

namespace Entalith.Join

/- A split may update every part of the state. An exact join carries
   the predecessor relation forward, including the origin of each state.
   Nothing here identifies states by their result value alone. -/
variable {I S : Type} (step : I → Bool → S → S)

def expand (Q : S → Prop) : List I → S → Prop
  | [], s => Q s
  | i::is, s => expand Q is (step i true s) ∧ expand Q is (step i false s)

def push (i : I) (P : S → Prop) (t : S) : Prop :=
  ∃ s, P s ∧ ∃ b, t = step i b s

def collect : List I → (S → Prop) → S → Prop
  | [], P => P
  | i::is, P => collect is (push step i P)

theorem exact_join (xs : List I) (P Q : S → Prop) :
    (∀ s, P s → expand step Q xs s) ↔ (∀ t, collect step xs P t → Q t) := by
  induction xs generalizing P with
  | nil => exact Iff.rfl
  | cons i is ih =>
    rw [collect, ← ih]
    constructor
    · rintro t _ ⟨s,atS,b,rfl⟩
      cases b
      · exact (t s atS).2
      · exact (t s atS).1
    · intro following s atS
      exact ⟨following _ ⟨s,atS,true,rfl⟩,following _ ⟨s,atS,false,rfl⟩⟩

def rule (xs : List I) (P Q : S → Prop) : Core.Rule (∀ s, P s → expand step Q xs s) :=
  ⟨∀ t, collect step xs P t → Q t,(exact_join step xs P Q).mpr⟩

/-- A looser invariant is a sufficient condition. It must cover every
    reachable state, and proving the continuation can become harder. -/
theorem cover (xs : List I) (P R Q : S → Prop)
    (includes : ∀ t, collect step xs P t → R t) (post : ∀ t, R t → Q t) :
    ∀ s, P s → expand step Q xs s :=
  (rule step xs P Q).rebuild (fun t h => post t (includes t h))

end Entalith.Join
