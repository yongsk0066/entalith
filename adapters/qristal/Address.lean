import library.address.Model
import adapters.qristal.Reduction

/- One chart, two integer objectives. Neither the maximum-flow algorithm nor
   the collector participates in the argument. -/
namespace Entalith.Address
open Qristal.GraphFace Directed Reduction Flow

abbrev Vertex := Fin 25

def vertices : Enumeration Vertex :=
  ⟨List.finRange 25, List.nodup_finRange _, List.mem_finRange⟩

inductive Group where
  | first | second | third
  deriving DecidableEq

def number : Group → Nat
  | .first => 0
  | .second => 1
  | .third => 2

private def label : Nat → Group
  | 0 => .first
  | 1 => .second
  | _ => .third

-- Only selected in-range entries are meaningful. Check dimensions and
-- bounds in the proposition itself before interpreting a request.
def vertex (n : Nat) : Vertex := ⟨n % 25, Nat.mod_lt _ (by decide)⟩

private def dimensions (a : Axis) : Bool :=
  a.groups.length == 25 && a.groups.all (· < 3) && a.mask < 2^25

def shape (r : Request) : Bool :=
  r.revision == 0x132a1f7aeb52f8fdc4203a1220038c009104d770a &&
  r.build >>> 256 == 1 && r.run < 3 && r.anchor < 25 && r.excess < 64 &&
  r.positions.length == 25 && r.rows.length == 27 &&
  decide (r.rows.map Occurrence.tag).Nodup &&
  r.rows.all (fun e => e.tag < 27 && e.start < 25 && e.finish < 25) &&
  dimensions r.x && dimensions r.y

structure Slice where
  base : Vertex
  k : Int
  es : List (Edge Vertex)
  z : Vertex → Int
  g : Vertex → Group
  marks : Nat
  retained : List Cut

def slice (r : Request) (b : Bool) : Slice :=
  let axis := if b then r.y else r.x
  let coord := if b then Point.y else Point.x
  let edges := r.rows.map fun e =>
    Edge.mk (vertex e.start) (vertex e.finish) (coord e.jump) e.weight (coord e.dual)
  ⟨vertex r.anchor, Int.ofNat r.excess + 1, edges,
   fun v => coord (r.positions[v.val]?.getD ⟨0, 0⟩),
   fun v => label (axis.groups[v.val]?.getD 0), axis.mask, axis.arcs⟩

namespace Slice

def keep (s : Slice) (v : Vertex) := s.marks.testBit v.val

def near (s : Slice) (y : Vertex → Int) :=
  energy s.es y < energy s.es s.z + s.k

def agrees (s : Slice) (v : Vertex) (y : Vertex → Int) :=
  y v - y s.base = s.z v - s.z s.base

def arcs (s : Slice) :=
  gather (·.source.val) (network s.z s.g s.k s.es)

def recorded (s : Slice) : List Cut :=
  s.arcs.map fun a => ⟨a.source.val, a.key, number a.left, number a.right, a.capacity.toNat⟩

structure Correct (s : Slice) : Prop where
  measured : s.recorded = s.retained
  minimum : ∀ y, energy s.es s.z ≤ energy s.es y
  directed : ∀ v, s.keep v = true → ∀ p : Vertex → Bool, p s.base ≠ p v →
    s.k ≤ sum (crossing s.z p) s.es
  positive : ∀ v, s.keep v = true → ∀ y, s.near y → s.agrees v y
  negative : ∀ v, s.keep v = false → ∃ y, s.near y ∧ ¬ s.agrees v y

private def color (a b c : Bool) : Group → Bool
  | .first => a
  | .second => b
  | .third => c

private def separated (s : Slice) (v : Vertex) (p : Group → Bool) :=
  p (s.g s.base) ≠ p (s.g v) → s.k ≤ cost p s.arcs

-- A cut that separates either way is charged. Test all eight colorings
-- once, independently of the number of marked vertices per group.
def cuts (s : Slice) : Bool :=
  decide (∀ a b c : Bool,
    cost (color a b c) s.arcs < s.k →
      vertices.vertices.all (fun v => decide (s.keep v = true →
        color a b c (s.g s.base) = color a b c (s.g v))) = true)

private theorem priced (s : Slice) (ok : s.cuts = true) (v : Vertex) (keep : s.keep v = true)
    (q : Group → Bool) : s.separated v q := by
  have val := of_decide_eq_true ok (q .first) (q .second) (q .third)
  have eq : color (q .first) (q .second) (q .third) = q := funext fun g => by cases g <;> rfl
  rw [eq] at val
  intro different
  apply Int.le_of_not_gt
  intro low
  have test := List.all_eq_true.mp (val low) v (vertices.covers v)
  exact different (of_decide_eq_true test keep)

private def rep (w : Proof) (g : Group) := vertex (w.reps[number g]?.getD 0)
private def moved (w : Proof) (v : Vertex) := w.alternative[v.val]?.getD 0

local instance (w f r : Int) : Decidable (tight w f r) := by
  unfold tight
  infer_instance

def feasibleRows (s : Slice) :=
  s.es.all fun e => decide (tight e.weight e.flow (residual s.z e))

def rival (s : Slice) (w : Proof) : Bool :=
  if w.alternative.isEmpty then vertices.vertices.all s.keep
  else w.alternative.length == 25 &&
    decide (energy s.es (moved w) < energy s.es s.z + s.k) &&
    vertices.vertices.all (fun v => s.keep v ||
      decide (moved w v - moved w s.base ≠ s.z v - s.z s.base))

private theorem competing (s : Slice) (w : Proof) (test : s.rival w = true)
    (v : Vertex) (low : s.keep v = false) : ∃ y, s.near y ∧ ¬ s.agrees v y := by
  unfold rival at test
  split at test
  · have := List.all_eq_true.mp test v (vertices.covers v)
    rw [low] at this
    contradiction
  obtain ⟨pair, each⟩ := Bool.and_eq_true_iff.mp test
  have here := List.all_eq_true.mp each v (vertices.covers v)
  rw [low, Bool.false_or] at here
  have affordable := of_decide_eq_true (Bool.and_eq_true_iff.mp pair).2
  have diff := of_decide_eq_true here
  exact ⟨moved w, affordable, diff⟩

def accepts (s : Slice) (w : Proof) : Bool :=
  decide (0 ≤ s.k) && s.feasibleRows && circulation.check s.es vertices &&
  (w.reps.length == 3 && w.reps.all (· < 25)) &&
  vertices.vertices.all (joined s.es s.z s.k (rep w ∘ s.g)) &&
  decide (s.recorded = s.retained) && s.cuts && s.rival w

theorem sound (s : Slice) (w : Proof) (h : s.accepts w = true) : s.Correct := by
  simp only [accepts, Bool.and_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨⟨⟨⟨⟨hk, rows⟩, bal⟩, _⟩, groups⟩, recorded⟩, costs⟩, alt⟩ := h
  have ok : feasible s.es s.z := fun e he => of_decide_eq_true (List.all_eq_true.mp rows e he)
  have flow := circulation.sound s.es vertices bal
  have group := groupedBy vertices groups
  have order : s.arcs.Perm (network s.z s.g s.k s.es) := gathered _ _
  exact ⟨recorded, fun y => optimal _ _ y ok flow,
    fun v keep => liftCuts ok hk group order (s.priced costs v keep),
    fun v keep => Reduction.stable ok flow hk group order (s.priced costs v keep),
    s.competing w alt⟩

end Slice


def erasures (r : Request) :=
  (vertices.vertices.filter fun v => !r.both.testBit v.val).flatMap fun v =>
    let col := (slice r false).z v + 7
    let row := (slice r true).z v + 7
    [row-1, row].flatMap fun y => [col-1, col].filterMap fun x =>
      if 0 ≤ x ∧ x < 29 ∧ 0 ≤ y ∧ y < 29 then some (29 * y + x).toNat else none

structure Valid (r : Request) : Prop where
  bound : shape r = true
  first : (slice r false).Correct
  second : (slice r true).Correct
  intersection : r.both = r.x.mask &&& r.y.mask
  cells : r.erasures = erasures r

def returned (r : Request) :=
  decide (r.both = r.x.mask &&& r.y.mask ∧ r.erasures = erasures r)

theorem certify (r : Request) (wx wy : Proof) (bound : shape r = true)
    (left : (slice r false).accepts wx = true) (right : (slice r true).accepts wy = true)
    (reported : returned r = true) : Valid r :=
  let both := of_decide_eq_true reported
  ⟨bound, Slice.sound _ _ left, Slice.sound _ _ right, both.1, both.2⟩

/-- Status is exact. A negative answer contains a rival in at least one
    axis. The other can stay at its measured optimum. -/
def Answer (s t : Slice) (v : Vertex) (fixed : Bool) : Prop :=
  if fixed then
    ∀ x y, s.near x → t.near y → s.agrees v x ∧ t.agrees v y
  else ∃ x y, s.near x ∧ t.near y ∧ ¬ (s.agrees v x ∧ t.agrees v y)

theorem Valid.answer {r : Request} (h : Valid r) (v : Vertex) :
    Answer (slice r false) (slice r true) v (r.both.testBit v.val) := by
  rw [h.intersection, Nat.testBit_and]
  let a := slice r false
  let b := slice r true
  change Answer a b v (a.keep v && b.keep v)
  have stay (axis : Bool) : (slice r axis).near (slice r axis).z := by
    unfold Slice.near
    change _ < _ + ((r.excess : Int) + 1)
    omega
  cases x : a.keep v with
  | false =>
    obtain ⟨move, near, diff⟩ := h.first.negative v x
    exact ⟨move, b.z, near, stay true, fun eq => diff eq.1⟩
  | true =>
    cases y : b.keep v with
    | false =>
      obtain ⟨move, near, diff⟩ := h.second.negative v y
      exact ⟨a.z, move, stay false, near, fun eq => diff eq.2⟩
    | true =>
      exact fun i j hi hj => ⟨h.first.positive v x i hi, h.second.positive v y j hj⟩

structure Contract (r : Request) (q : Query) : Prop where
  valid : Valid r
  index : q.vertex < 25
  measured : r.both.testBit q.vertex = q.fixed
  guarantee : Answer (slice r false) (slice r true) (vertex q.vertex) q.fixed

def matchesQuery (r : Request) (q : Query) :=
  decide (q.vertex < 25 ∧ r.both.testBit q.vertex = q.fixed)

theorem locate (r : Request) (q : Query) (h : Valid r)
    (ok : matchesQuery r q = true) : Contract r q := by
  obtain ⟨index, answer⟩ := of_decide_eq_true ok
  refine ⟨h, index, answer, ?_⟩
  have eq : (vertex q.vertex).val = q.vertex := Nat.mod_eq_of_lt index
  have both := h.answer (vertex q.vertex)
  rw [eq, answer] at both
  exact both

end Entalith.Address
