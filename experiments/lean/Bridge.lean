import adapters.qristal.Flow
import Recovery

namespace Study
open Qristal.GraphFace

universe u v

structure Claim (X : Type u) where
  domain : X → Prop
  assumes : X → Prop
  guarantees : X → Prop

def Holds {X : Type u} (c : Claim X) :=
  ∀ x, c.domain x → c.assumes x → c.guarantees x

theorem transport {X : Type u} {Y : Type v} {c : Claim X} {s : Claim Y}
    (R : X → Y → Prop) (hs : Holds s)
    (cover : ∀ x, c.domain x → c.assumes x →
      ∃ y, s.domain y ∧ s.assumes y ∧ R x y)
    (preserve : ∀ x y, R x y → s.guarantees y → c.guarantees x) :
    Holds c := by
  intro x hd ha
  obtain ⟨y, hy, hya, hr⟩ := cover x hd ha
  exact preserve x y hr (hs y hy hya)

variable {V : Type} [DecidableEq V]

open Entalith.Flow

def optimum (es : List (Edge V)) (z : V → Int) : Claim (V → Int) where
  domain _ := True
  assumes _ := feasible es z ∧ balanced es
  guarantees y := energy es z ≤ energy es y

def indexed (es : List (Edge V)) (z : V → Int) : Claim (V → Int) where
  domain _ := True
  assumes _ := feasible es z ∧ ∀ v, net es v = 0
  guarantees h := energy es z ≤ energy es (shifted z h)

theorem shifted_minimum (es : List (Edge V)) (z : V → Int)
    (vs : List V) (nd : vs.Nodup) (allV : ∀ v, v ∈ vs) : Holds (indexed es z) := by
  have hs : Holds (optimum es z) := fun y _ prem => optimal es z y prem.1 prem.2
  apply transport (fun h y => y = shifted z h) hs
  · intro h _ prem
    exact ⟨shifted z h, trivial, ⟨prem.1, zero_net_balanced es vs nd allV prem.2⟩, rfl⟩
  · intro h y eq hy
    subst y
    exact hy

open Qristal.Recovery

theorem inhabited_payload {G C R P : Type} {admitted : G → C → Prop}
    (proof : Cover admitted R) (parse : C → Option P) (p : P)
    (one : ∀ j c, proof.outer j c → parse c = some p)
    (existsCode : ∃ c, Possible admitted c) :
    (∃ c, Possible admitted c ∧ parse c = some p) ∧
    (∀ c, Possible admitted c → parse c = some p) := by
  obtain ⟨c, hc⟩ := existsCode
  have agree := geometry_cover_payload proof parse p one
  exact ⟨⟨c, hc, agree c hc⟩, agree⟩

-- Reject the proposed generalizations by proving their negations.
theorem no_widening :
    ¬ ((∀ n : Nat, n ≤ 3 → n ≤ 3) → (∀ n : Nat, n ≤ 3)) := by
  intro widen
  have bad := widen (fun _ hn => hn) 4
  omega

theorem empty_agreement :
    (∀ c : Bool, Possible (fun (_ : Unit) (_ : Bool) => False) c → c = true) ∧
    ¬ (∃ c : Bool, Possible (fun (_ : Unit) (_ : Bool) => False) c) := by
  constructor
  · rintro c ⟨_, h⟩
    exact h.elim
  · rintro ⟨_, _, h⟩
    exact h

theorem unbalanced_edge :
    ∃ (es : List (Edge Bool)) (z y : Bool → Int),
      feasible es z ∧ energy es y < energy es z := by
  refine ⟨[⟨false, true, 0, 1, 1⟩], (fun x => if x then 1 else 0), (fun _ => 0), ?_, ?_⟩
  · intro e he
    simp only [List.mem_singleton] at he
    subst e
    unfold tight
    decide
  · decide

#print axioms no_widening
#print axioms empty_agreement
#print axioms unbalanced_edge
#print axioms transport
#print axioms zero_net_balanced
#print axioms shifted_minimum
#print axioms inhabited_payload
end Study
