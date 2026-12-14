/- A claim is a predicate on one typed subject. Put the observations, graph,
   or invocation in the subject or in the predicate's parameters. -/
namespace Entalith.Core

universe u

structure Claim (X : Type u) where
  domain : X → Prop
  assumes : X → Prop
  guarantees : X → Prop

variable {X : Type u}

def Claim.applies (c : Claim X) (x : X) : Prop :=
  c.domain x ∧ c.assumes x

def Holds (c : Claim X) : Prop :=
  ∀ x, c.domain x → c.assumes x → c.guarantees x

/-- A claim can be true on an empty domain. A consumer requiring an actual
    instance must establish this separate premise. -/
def Realized (c : Claim X) : Prop := ∃ x, c.applies x

/-- Evidence for `src` can serve `dst` where the latter applies. -/
structure Entails (src dst : Claim X) : Prop where
  scope : ∀ x, dst.applies x → src.applies x
  post : ∀ x, dst.applies x → src.guarantees x → dst.guarantees x

variable {a b c : Claim X}

theorem Entails.refl (a : Claim X) : Entails a a :=
  ⟨fun _ h => h, fun _ _ h => h⟩

theorem Entails.trans (ab : Entails a b) (bc : Entails b c) : Entails a c :=
  ⟨fun x h => ab.scope x (bc.scope x h),
   fun x h g => bc.post x h (ab.post x (bc.scope x h) g)⟩

/-- M1. The implication is used only with its domain and assumptions. -/
theorem entailment_sound (ab : Entails a b) (ha : Holds a) : Holds b := by
  intro x d s
  have h := ab.scope x ⟨d, s⟩
  exact ab.post x ⟨d, s⟩ (ha x h.1 h.2)

theorem Entails.realized (ab : Entails a b) (hb : Realized b) : Realized a := by
  obtain ⟨x, h⟩ := hb
  exact ⟨x, ab.scope x h⟩

/-- M4. Restricting the input or strengthening assumptions is safe. Removing
    a premise requires a proof on the resulting domain. -/
theorem scope_preservation (ha : Holds a) (d s : X → Prop)
    (inside : ∀ x, d x → a.domain x)
    (supply : ∀ x, d x → s x → a.assumes x) :
    Holds ⟨d, s, a.guarantees⟩ :=
  entailment_sound
    ⟨fun x h => ⟨inside x h.1, supply x h.1 h.2⟩, fun _ _ g => g⟩ ha

theorem Holds.restrict (ha : Holds a) (d : X → Prop)
    (inside : ∀ x, d x → a.domain x) : Holds ⟨d, a.assumes, a.guarantees⟩ :=
  scope_preservation ha d a.assumes inside (fun _ _ h => h)

/-- Use an independently proved claim to supply the next claim's assumption.
    Preserve the first claim's domain and all its assumptions. -/
theorem Holds.discharge (ha : Holds a) (hb : Holds b)
    (inside : ∀ x, a.applies x → b.domain x)
    (provide : ∀ x, a.applies x → a.guarantees x → b.assumes x) :
    Holds ⟨a.domain, a.assumes, b.guarantees⟩ :=
  fun x d s => hb x (inside x ⟨d, s⟩) (provide x ⟨d, s⟩ (ha x d s))

end Entalith.Core
