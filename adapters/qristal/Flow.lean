import GraphFace

namespace Entalith.Flow
open Qristal.GraphFace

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

end Entalith.Flow
