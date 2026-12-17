import adapters.qristal.Directed

/- Certify a reduction by its result. Row numbers distinguish occurrences,
   including parallel equal rows. The group numbers need no canonical order. -/
namespace Reduction
open Qristal.GraphFace Directed

variable {V G : Type} {es : List (Edge V)} {z : V → Int} {k : Int}

/-- The two directed slots of one occurrence. -/
def slot (i : Nat) (reverse : Bool) := 2 * i + (if reverse then 1 else 0)

theorem decode (i : Nat) (reverse : Bool) :
    slot i reverse / 2 = i ∧ (decide (slot i reverse % 2 = 1)) = reverse := by
  cases reverse <;> simp [slot] <;> omega

theorem unique {i j : Nat} {a b : Bool} (h : slot i a = slot j b) : i = j ∧ a = b := by
  have u := decode i a
  rw [h] at u
  have v := decode j b
  exact ⟨u.1.symm.trans v.1, u.2.symm.trans v.2⟩

theorem reindex {xs ys : List (Edge V)} (h : xs.Perm ys) (y : V → Int) :
    energy xs y = energy ys y := by
  unfold energy
  induction h with
  | nil => rfl
  | cons _ _ ih => rw [sum, sum, ih]
  | swap => simp only [sum]; omega
  | trans _ _ ih jh => exact ih.trans jh

structure Arc (V G : Type) where
  source : V
  key : Nat
  left : G
  right : G
  capacity : Int

def charge (q : G → Bool) (a : Arc V G) : Int :=
  if q a.left = false ∧ q a.right = true then a.capacity else 0

def cost (q : G → Bool) (arcs : List (Arc V G)) := (arcs.map (charge q)).sum

private theorem add (q : G → Bool) (xs ys : List (Arc V G)) :
    cost q (xs ++ ys) = cost q xs + cost q ys := by
  simp [cost]

theorem reordered {xs ys : List (Arc V G)} (h : xs.Perm ys) (q : G → Bool) :
    cost q xs = cost q ys := by
  unfold cost
  induction h with
  | nil => rfl
  | cons _ _ ih => simp only [List.map_cons, List.sum_cons, ih]
  | swap => simp only [List.map_cons, List.sum_cons]; omega
  | trans _ _ ih jh => exact ih.trans jh

variable [DecidableEq G]

def offer (u : V) (i : Nat) (a b : G) (k c : Int) : List (Arc V G) :=
  if a = b ∨ c = 0 then [] else [⟨u, i, a, b, min k c⟩]

def row (z : V → Int) (g : V → G) (k : Int) (i : Nat) (e : Edge V) :=
  if residual z e = 0 then
    offer e.src (slot i false) (g e.src) (g e.dst) k (e.weight - e.flow) ++
    offer e.dst (slot i true) (g e.dst) (g e.src) k (e.weight + e.flow)
  else []

def network (z : V → Int) (g : V → G) (k : Int) (es : List (Edge V)) (i := 0) :=
  (es.zipIdx i).flatMap fun (e, j) => row z g k j e

private theorem billed (q : G → Bool) (u : V) (i : Nat) (a b : G) (c : Int) (hk : 0 ≤ k) :
    cost q (offer u i a b k c) =
      if q a = false ∧ q b = true then min k c else 0 := by
  unfold offer
  split
  · rename_i h
    rcases h with rfl | rfl
    · simp [cost]
    · simp [cost, Int.min_def]; omega
  · simp [cost, charge]

private theorem account (z : V → Int) (g : V → G) (q : G → Bool)
    (i : Nat) (e : Edge V) (hk : 0 ≤ k) :
    cost q (row z g k i e) = min k (crossing z (q ∘ g) e) := by
  unfold row crossing
  by_cases h : residual z e = 0
  · rw [ite_eq_left h, ite_eq_left h, add, billed _ _ _ _ _ _ hk, billed _ _ _ _ _ _ hk]
    cases a : q (g e.src) <;> cases b : q (g e.dst) <;> simp [a, b] <;> omega
  · simp [h, cost]; omega

/-- Contraction drops internal movements and nonzero lengths. Capping an
    individual price preserves the cut cost up to the requested threshold. -/
theorem preserves (ok : feasible es z) (hk : 0 ≤ k) (g : V → G) (q : G → Bool) (i : Nat) :
    min k (cost q (network z g k es i)) = min k (sum (crossing z (q ∘ g)) es) := by
  induction es generalizing i with
  | nil => simp [network, cost, sum]
  | cons e rest ih =>
    have tail : feasible rest z := fun x h => ok x (.tail _ h)
    have h := ih tail (i+1)
    have total : 0 ≤ sum (crossing z (q ∘ g)) rest := by
      rw [← cut_cost rest z _ tail]
      exact (face rest z _ tail).1
    have part : 0 ≤ crossing z (q ∘ g) e := by
      have he := ok e (.head _)
      rw [← unit_crossing z _ e he]
      exact gap_nonneg he.1 he.2.1 _
    have split : network z g k (e :: rest) i = row z g k i e ++ network z g k rest (i + 1) := by
      simp [network]
    rw [split, sum]
    rw [add, account _ _ _ _ _ hk]
    omega

/-- Any cheap original cut is constant within every certified group. Test
    both orientations on the smaller graph, in any adjacency order. -/
theorem liftCuts {g : V → G} {rep : G → V} {a b : V} {arcs : List (Arc V G)}
    (ok : feasible es z) (hk : 0 ≤ k) (group : Groups es z k (rep ∘ g))
    (order : arcs.Perm (network z g k es))
    (cuts : ∀ q : G → Bool, q (g a) ≠ q (g b) → k ≤ cost q arcs)
    (p : V → Bool) (diff : p a ≠ p b) : k ≤ sum (crossing z p) es := by
  by_cases low : sum (crossing z p) es < k
  · let q := p ∘ rep
    have eq : q ∘ g = p := funext (same ok group p low)
    have h := cuts q (by change (q ∘ g) a ≠ (q ∘ g) b; rw [eq]; exact diff)
    rw [reordered order] at h
    have bound := preserves ok hk g q 0
    rw [eq] at bound
    omega
  · omega

theorem stable {g : V → G} {rep : G → V} {a b : V} {arcs : List (Arc V G)}
    (ok : feasible es z) (balance : balanced es) (hk : 0 ≤ k)
    (group : Groups es z k (rep ∘ g)) (order : arcs.Perm (network z g k es))
    (cuts : ∀ q : G → Bool, q (g a) ≠ q (g b) → k ≤ cost q arcs)
    (y : V → Int) (near : energy es y < energy es z + k) : y b - y a = z b - z a := by
  let h (v : V) := y v - z v
  have lower := (cut_persistency es z a b k ok balance).mpr (liftCuts ok hk group order cuts) h
  have eq : shifted z h = y := funext fun v => by unfold shifted h; omega
  rw [eq] at lower
  have eqh : h a = h b := Decidable.byContradiction fun diff => (Int.not_le_of_gt near) (lower diff)
  unfold h at eqh
  omega

-- The implementation groups incidences by source. Keep insertion stable
-- so an equal source retains the order of its directional slot numbers.
private def insertBy {α : Type} (key : α → Nat) (a : α) : List α → List α
  | [] => [a]
  | x :: xs => if key a ≤ key x then a :: x :: xs else x :: insertBy key a xs

private theorem inserted {α : Type} (key : α → Nat) (a : α) (xs : List α) :
    (insertBy key a xs).Perm (a :: xs) := by
  induction xs with
  | nil => exact .refl _
  | cons x xs ih =>
    rw [insertBy]
    split
    · exact .refl _
    · exact (.trans (.cons x ih) (.swap _ _ xs))

def gather {α : Type} (key : α → Nat) (xs : List α) := xs.foldr (insertBy key) []

theorem gathered {α : Type} (key : α → Nat) (xs : List α) : (gather key xs).Perm xs := by
  induction xs with
  | nil => exact .refl _
  | cons x xs ih => exact .trans (inserted key x (gather key xs)) (.cons x ih)

def joined [DecidableEq V] (edges : List (Edge V)) (atPoint : V → Int)
    (limit : Int) (toRep : V → V) (v : V) : Bool :=
  let u := toRep v
  decide (u = v) || edges.any fun e =>
    decide (e.src = u ∧ e.dst = v ∧ residual atPoint e = 0 ∧
      limit ≤ e.weight - e.flow ∧ limit ≤ e.weight + e.flow)

theorem groupedBy [DecidableEq V] (vertices : Entalith.Flow.Enumeration V) {rep : V → V}
    (ok : vertices.vertices.all (joined es z k rep) = true) : Groups es z k rep := by
  intro v
  have good := List.all_eq_true.mp ok v (vertices.covers v)
  unfold joined at good
  rcases Bool.or_eq_true_iff.mp good with eq | path
  · rw [of_decide_eq_true eq]
    exact ⟨.stay _, .stay _⟩
  obtain ⟨e, mem, test⟩ := List.any_eq_true.mp path
  obtain ⟨a, d, r, fw, bw⟩ := of_decide_eq_true test
  have go := Reach.forward (k := k) e mem r fw
  have back := Reach.backward (k := k) e mem r bw
  rw [a, d] at go back
  exact ⟨back, go⟩

end Reduction
