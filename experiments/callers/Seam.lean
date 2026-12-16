import experiments.callers.Reduction

/- Two actual cut networks at the chart's seam proposal. Check the three
   group labels by short paths. Check all eight cuts on those labels instead
   of trusting the implementation that pushed a flow between two of them. -/
namespace Seam
open Qristal.GraphFace Entalith.Flow Directed Reduction

inductive Run where
  | original | reversed | raised
  deriving DecidableEq

abbrev V := Fin 25
inductive Group where
  | bridge | hub | tip
  deriving DecidableEq

def vertices : Enumeration V :=
  ⟨List.finRange 25, List.nodup_finRange _, List.mem_finRange⟩

def posn (b : Bool) (v : V) : Int :=
  match v.val with
  | 0 => 0
  | 1 => if b then 0 else 1
  | 2 => if b then 1 else 0
  | 3 => 1
  | n => Int.ofNat (if b then (n - 4) / 7 else (n - 4) % 7) - 7

structure Row where
  start : V
  finish : V
  x : Int
  y : Int
  weight : Int
  dual : Int

def Row.edge (r : Row) (b : Bool) : Edge V :=
  ⟨r.start, r.finish, if b then r.y else r.x, r.weight, if b then r.dual else 0⟩

def original (s : Run) : List Row :=
  [⟨0, 1, 1, 0, 8, 0⟩,
   ⟨0, 2, 0, 1, 2, 0⟩,
   ⟨0, 2, 0, 1, 2, 0⟩,
   ⟨1, 2, -1, 1, 2, 0⟩,
   ⟨0, 3, 1, 1, if s = .raised then 7 else 6, -1⟩,
   ⟨0, 3, 1, 0, 1, 1⟩] ++
  (vertices.vertices.drop 4).map fun j => ⟨0, j, posn false j, posn true j, 8, 0⟩

def tagged (s : Run) :=
  let rs := (original s).zipIdx
  if s = .original then rs else rs.reverse

def rows (s : Run) (b : Bool) := (tagged s).map fun t => t.1.edge b

/-- The caller labels each occurrence before the permutation. Recover that
    label and the traversal direction from the actual adjacency index. -/
def originalSlot (s : Run) (index : Nat) : Option Nat :=
  ((tagged s)[index / 2]?).map fun p => slot p.2 (decide (index % 2 = 1))

def atIndex (s : Run) (i : Fin 27) := if s = .original then i.val else 26 - i.val

theorem alignment (s : Run) :
    ∀ (i : Fin 27) (dir : Bool), originalSlot s (slot (atIndex s i) dir) = some (slot i.val dir) := by
  cases s <;> decide

theorem unchanged (b : Bool) (y : V → Int) :
    energy (rows .reversed b) y = energy (rows .original b) y :=
  reindex (List.Perm.map (fun (t : Row × Nat) => t.1.edge b)
    (List.reverse_perm (original .original).zipIdx)) y

def group (s : Run) (b : Bool) (v : V) : Group :=
  if v = 2 then .bridge else if v = 3 ∧ b = true ∧ s ≠ .raised then .tip else .hub

def rep : Group → V
  | .hub => 0
  | .bridge => 2
  | .tip => 3

def marked (s : Run) (b : Bool) (v : V) := decide (group s b v ≠ .tip)

def both (s : Run) (v : V) := marked s false v && marked s true v

theorem tightRows (s : Run) (b : Bool) : feasible (rows s b) (posn b) := by
  unfold feasible tight
  cases s <;> cases b <;> decide

theorem balancedRows (s : Run) (b : Bool) : balanced (rows s b) := by
  apply (circulation (V := V)).sound _ vertices
  cases s <;> cases b <;> rfl

private def joined (s : Run) (b : Bool) (v : V) : Bool :=
  let u := rep (group s b v)
  decide (u = v) || (rows s b).any fun e =>
    decide (e.src = u ∧ e.dst = v ∧ residual (posn b) e = 0 ∧
      6 ≤ e.weight - e.flow ∧ 6 ≤ e.weight + e.flow)

theorem grouping (s : Run) (b : Bool) : Groups (rows s b) (posn b) 6 (rep ∘ group s b) := by
  have ok : vertices.vertices.all (joined s b) = true := by cases s <;> cases b <;> rfl
  intro v
  have good := List.all_eq_true.mp ok v (vertices.covers v)
  unfold joined at good
  rcases Bool.or_eq_true_iff.mp good with eq | path
  · change Reach _ _ _ v (rep (group s b v)) ∧ Reach _ _ _ (rep (group s b v)) v
    rw [of_decide_eq_true eq]
    exact ⟨.stay _, .stay _⟩
  obtain ⟨e, mem, test⟩ := List.any_eq_true.mp path
  obtain ⟨a, d, r, fw, bw⟩ := of_decide_eq_true test
  have go := Reach.forward (k := 6) e mem r fw
  have back := Reach.backward (k := 6) e mem r bw
  rw [a, d] at go back
  exact ⟨back, go⟩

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

def arcs (s : Run) (b : Bool) :=
  gather (·.source.val) (network (posn b) (group s b) 6 (rows s b))

def color (x y t : Bool) : Group → Bool
  | .hub => x
  | .bridge => y
  | .tip => t

private theorem checkCuts (s : Run) (b : Bool) :
    ∀ x y t : Bool, x ≠ y → 6 ≤ cost (color x y t) (arcs s b) := by
  cases s <;> cases b <;> decide

theorem cuts (s : Run) (b : Bool) (v : V) (markedV : marked s b v = true)
    (q : Group → Bool) (diff : q (group s b 0) ≠ q (group s b v)) : 6 ≤ cost q (arcs s b) := by
  have eq : color (q .hub) (q .bridge) (q .tip) = q := funext fun i => by cases i <;> rfl
  have bound := checkCuts s b (q .hub) (q .bridge) (q .tip)
  rw [eq] at bound
  have good := of_decide_eq_true markedV
  change q .hub ≠ q (group s b v) at diff
  cases e : group s b v <;> rw [e] at diff good
  · exact bound diff
  · exact False.elim (diff rfl)
  · exact False.elim (good rfl)

theorem fixed (s : Run) (b : Bool) (v : V) (keep : marked s b v = true)
    (y : V → Int) (bound : energy (rows s b) y ≤ energy (rows s b) (posn b) + 5) :
    y v - y 0 = posn b v - posn b 0 :=
  Reduction.stable (tightRows s b) (balancedRows s b) (by decide : (0 : Int) ≤ 6)
    (grouping s b) (gathered (·.source.val) _) (cuts s b v keep) y (by omega)

theorem minimal (s : Run) (b : Bool) (y : V → Int) :
    energy (rows s b) (posn b) ≤ energy (rows s b) y :=
  optimal _ _ _ (tightRows s b) (balancedRows s b)

theorem pair (s : Run) (v : V) (keep : both s v = true) (x y : V → Int)
    (a : energy (rows s false) x ≤ energy (rows s false) (posn false) + 5)
    (b : energy (rows s true) y ≤ energy (rows s true) (posn true) + 5) :
    (x v - x 0, y v - y 0) = (posn false v, posn true v) := by
  obtain ⟨l, r⟩ := Bool.and_eq_true_iff.mp keep
  rw [fixed s false v l x a, fixed s true v r y b]
  exact Prod.ext (Int.sub_zero _) (Int.sub_zero _)

def move (v : V) := if v = 3 then 0 else posn true v

theorem threshold :
    let increase (s : Run) := energy (rows s true) move - energy (rows s true) (posn true)
    move 3 - move 0 ≠ posn true 3 - posn true 0 ∧
    increase .original = 5 ∧ increase .reversed = 5 ∧ increase .raised = 6 ∧
    both .original 3 = false ∧ both .reversed 3 = false ∧ both .raised 3 = true := by decide

def Near (s : Run) (b : Bool) (y : V → Int) :=
  energy (rows s b) y ≤ energy (rows s b) (posn b) + 5

/-- In these three captures we can explain every clear combined bit with
    one feasible alternative. A clear bit from other calls can mean less. -/
theorem exactMask (s : Run) (v : V) :
    both s v = true ↔ ∀ x y, Near s false x → Near s true y →
      (x v - x 0, y v - y 0) = (posn false v, posn true v) := by
  refine ⟨pair s v, ?_⟩
  intro fixed
  cases ok : both s v with
  | true => rfl
  | false =>
    have missed : ∀ i : V, both s i = false → i = 3 ∧ s ≠ .raised := by cases s <;> decide
    obtain ⟨rfl, weak⟩ := missed v ok
    have near : Near s true move := by
      unfold Near
      cases s <;> first | decide | contradiction
    have still : Near s false (posn false) := by unfold Near; omega
    have impossible := congrArg Prod.snd (fixed _ _ still near)
    exact absurd impossible (by decide)

end Seam
