import GraphFace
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

def indicator (v x : V) : Int := if x = v then 1 else 0

-- A flow contributes once at the head and once with opposite sign at the tail.
def net (es : List (Edge V)) (v : V) :=
  sum (fun e => e.flow * delta (indicator v) e) es

def expand (h : V → Int) : List V → V → Int
  | [], _ => 0
  | v :: vs, x => h v * indicator v x + expand h vs x

theorem expand_eq (h : V → Int) (vs : List V) (x : V) (nd : vs.Nodup) :
    expand h vs x = if x ∈ vs then h x else 0 := by
  induction vs with
  | nil => simp [expand]
  | cons v vs ih =>
    obtain ⟨hn, ht⟩ := List.nodup_cons.mp nd
    by_cases eq : x = v
    · subst x
      simp [expand, ih ht, indicator, hn]
    · simp [expand, ih ht, indicator, eq]

omit [DecidableEq V] in
theorem split_sum (es : List (Edge V)) (a : Int) (f g : V → Int) :
    sum (fun e => e.flow * delta (fun x => a * f x + g x) e) es =
    a * sum (fun e => e.flow * delta f e) es + sum (fun e => e.flow * delta g e) es := by
  induction es with
  | nil => simp [sum]
  | cons e es ih =>
    simp only [sum, ih]
    simp only [delta]
    rw [Int.mul_sub, Int.mul_add, Int.mul_add, Int.mul_left_comm e.flow a,
        Int.mul_left_comm e.flow a, Int.mul_add a, Int.mul_sub e.flow,
        Int.mul_sub e.flow, Int.mul_sub a]
    omega

theorem zero_net_balanced (es : List (Edge V)) (vs : List V)
    (nd : vs.Nodup) (allV : ∀ v, v ∈ vs) (hz : ∀ v, net es v = 0) : balanced es := by
  intro h
  have aux (xs : List V) : sum (fun e => e.flow * delta (expand h xs) e) es = 0 := by
    induction xs with
    | nil =>
      clear hz
      induction es with
      | nil => rfl
      | cons e es ih => simp [sum, delta, expand] at ih ⊢; exact ih
    | cons v xs ih =>
      change sum (fun e => e.flow * delta (fun x => h v * indicator v x + expand h xs x) e) es = 0
      rw [split_sum, ih, show sum _ es = 0 from hz v]
      simp
  have same : expand h vs = h := funext fun x => by simp [expand_eq h vs x nd, allV]
  exact same ▸ aux vs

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
