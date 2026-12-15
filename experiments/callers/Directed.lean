import adapters.qristal.FlowCertificate

/- A certificate for a relative integer address. The kernel needs neither
   a max-flow implementation nor a log of the order of its augmentations. -/
namespace Directed
open Qristal.GraphFace

variable {V : Type} {es : List (Edge V)} {z : V → Int} {k : Int}

/-- A group label names a representative vertex. It suffices that expensive
    arcs connect each member to the representative in both directions. -/
inductive Reach (es : List (Edge V)) (z : V → Int) (k : Int) : V → V → Prop
  | stay (u) : Reach es z k u u
  | forward (e : Edge V) (mem : e ∈ es) (zero : residual z e = 0) (cap : k ≤ e.weight - e.flow) :
      Reach es z k e.src e.dst
  | backward (e : Edge V) (mem : e ∈ es) (zero : residual z e = 0) (cap : k ≤ e.weight + e.flow) :
      Reach es z k e.dst e.src
  | chain {u v w} : Reach es z k u v → Reach es z k v w → Reach es z k u w

def Groups (es : List (Edge V)) (z : V → Int) (k : Int) (rep : V → V) : Prop :=
  ∀ v, Reach es z k v (rep v) ∧ Reach es z k (rep v) v

private theorem nonnegative (ok : feasible es z) (p : V → Bool) :
    0 ≤ sum (crossing z p) es := by
  rw [← cut_cost es z p ok]
  exact (face es z _ ok).1

private theorem one (ok : feasible es z) (p : V → Bool) (e : Edge V) (mem : e ∈ es) :
    crossing z p e ≤ sum (crossing z p) es := by
  induction es with
  | nil => contradiction
  | cons a xs ih =>
    have rest : feasible xs z := fun i hi => ok i (.tail _ hi)
    rw [sum]
    rcases List.mem_cons.mp mem with eq | inside
    · subst a
      have := nonnegative rest p
      omega
    have h := ih rest inside
    have before : 0 ≤ crossing z p a := by
      have val := ok a (.head _)
      rw [← unit_crossing z p a val]
      exact gap_nonneg val.1 val.2.1 _
    omega

theorem Reach.closed {u v : V} (path : Reach es z k u v) (ok : feasible es z) (p : V → Bool)
    (low : sum (crossing z p) es < k) : p u = false → p v = false := by
  induction path with
  | stay => exact id
  | chain _ _ ih jh => exact fun h => jh (ih h)
  | forward e mem zero cap =>
    intro left
    have cost := one ok p e mem
    cases right : p e.dst
    · rfl
    simp [crossing, zero, left, right] at cost
    omega
  | backward e mem zero cap =>
    intro right
    have cost := one ok p e mem
    cases left : p e.src
    · rfl
    simp [crossing, zero, left, right] at cost
    omega

theorem same {rep : V → V} (ok : feasible es z) (groups : Groups es z k rep)
    (p : V → Bool) (low : sum (crossing z p) es < k) (v : V) : p (rep v) = p v := by
  obtain ⟨there, back⟩ := groups v
  have a := there.closed ok p low
  have b := back.closed ok p low
  cases x : p v <;> cases y : p (rep v) <;> simp [x, y] at *

/-- One signed amount per original row. Parallel edges keep distinct
    positions. Its admissible range clamps both directions to the target. -/
structure Ticket (V : Type) where
  edge : Edge V
  sent : Int

def cap (target price : Int) : Int := if price ≤ target then price else target

def fits (z : V → Int) (k : Int) (r : Ticket V) : Prop :=
  let e := r.edge
  if residual z e = 0 then
    -cap k (e.weight + e.flow) ≤ r.sent ∧ r.sent ≤ cap k (e.weight - e.flow)
  else r.sent = 0

def grouped (rep : V → V) (r : Ticket V) : Edge V :=
  ⟨rep r.edge.src, rep r.edge.dst, 0, 0, r.sent⟩

def circuit (rep : V → V) (a b : V) (k : Int) (rs : List (Ticket V)) : List (Edge V) :=
  ⟨rep b, rep a, 0, 0, k⟩ :: rs.map (grouped rep)

structure Sends (es : List (Edge V)) (z : V → Int) (k : Int) (rep : V → V)
    (a b : V) (rs : List (Ticket V)) : Prop where
  rows : rs.map Ticket.edge = es
  prices : ∀ r ∈ rs, fits z k r
  conserved : balanced (circuit rep a b k rs)

private theorem tariff {rep : V → V} (p : V → Bool) (constant : ∀ v, p (rep v) = p v)
    (r : Ticket V) (h : fits z k r) :
    (grouped rep r).flow * delta (lift p) (grouped rep r) ≤ crossing z p r.edge := by
  simp only [grouped, delta, lift, constant, bit]
  unfold fits at h
  dsimp only at h
  by_cases zero : residual z r.edge = 0
  · rw [ite_eq_left zero] at h
    have bound (a : Int) : cap k a ≤ a := by unfold cap; split <;> omega
    have positive := bound (r.edge.weight - r.edge.flow)
    have negative := bound (r.edge.weight + r.edge.flow)
    cases x : p r.edge.src <;> cases y : p r.edge.dst <;>
      simp [crossing, zero, x, y, -Std.le_refl] <;> omega
  · rw [ite_eq_right zero] at h
    simp only [crossing, ite_eq_right zero, h, Int.zero_mul, Int.le_refl]

private theorem toll {rep : V → V} (p : V → Bool) (constant : ∀ v, p (rep v) = p v)
    (rs : List (Ticket V)) (prices : ∀ r ∈ rs, fits z k r) :
    sum (fun e => e.flow * delta (lift p) e) (rs.map (grouped rep)) ≤
      sum (crossing z p) (rs.map Ticket.edge) := by
  induction rs with
  | nil => exact Int.le_refl _
  | cons r rs ih =>
    simp only [List.map_cons, sum]
    exact Int.add_le_add (tariff p constant r (prices r (.head _)))
      (ih fun t m => prices t (.tail _ m))

theorem direction {rep : V → V} {a b : V} {rs : List (Ticket V)}
    (ok : feasible es z) (groups : Groups es z k rep) (sent : Sends es z k rep a b rs)
    (p : V → Bool) (left : p a = false) (right : p b = true) : k ≤ sum (crossing z p) es := by
  by_cases low : sum (crossing z p) es < k
  · have constant := same ok groups p low
    have net := sent.conserved (lift p)
    have price := toll p constant rs sent.prices
    rw [sent.rows] at price
    rw [circuit, sum] at net
    have back : delta (lift p) (⟨rep b, rep a, 0, 0, k⟩ : Edge V) = -1 := by
      simp [delta, lift, constant, left, right, bit]
    rw [back] at net
    change k * (-1) + _ = 0 at net
    rw [Int.mul_neg, Int.mul_one] at net
    omega
  · omega

/-- This is sufficient even if quota or cancellation left other pairs open. -/
theorem fixed {rep : V → V} {a b : V} {rs sr : List (Ticket V)}
    (ok : feasible es z) (flow : balanced es) (groups : Groups es z k rep)
    (forward : Sends es z k rep a b rs) (reverse : Sends es z k rep b a sr)
    (y : V → Int) (near : energy es y < energy es z + k) : y b - y a = z b - z a := by
  have cuts : ∀ p : V → Bool, p a ≠ p b → k ≤ sum (crossing z p) es := by
    intro p diff
    cases x : p a <;> cases t : p b
    · exact False.elim (diff (x.trans t.symm))
    · exact direction ok groups forward p x t
    · exact direction ok groups reverse p t x
    · exact False.elim (diff (x.trans t.symm))
  let h (v : V) := y v - z v
  have eq : shifted z h = y := funext fun v => by unfold shifted h; omega
  have lower := (cut_persistency es z a b k ok flow).mpr cuts h
  rw [eq] at lower
  have sameH : h a = h b := Decidable.byContradiction fun diff => (Int.not_le_of_gt near) (lower diff)
  unfold h at sameH
  omega

end Directed
