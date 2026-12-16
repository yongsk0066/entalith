import experiments.callers.Pinned
import experiments.callers.Seam

/- Capture the calls by value. Every field here is compared with a literal
   input to the kernel, including the order of both enumeration passes. -/
namespace Seam
open Qristal.GraphFace Reduction

def number : Group → Int
  | .bridge => 0
  | .hub => 1
  | .tip => 2

def physical (v : V) := [posn false v + 7, posn true v + 7]
def pixel (v : V) := (physical v).map fun n => 24 + 6 * n

theorem anchor : ∀ v : V, pixel v = [66, 66] ↔ v = 0 := by decide

def erased (s : Run) :=
  (vertices.vertices.filter fun v => !(both s v)).flatMap fun v =>
    let col := posn false v + 7
    let r := posn true v + 7
    [r-1, r].flatMap fun y => [col-1, col].filterMap fun x =>
      if 0 ≤ x ∧ x < 29 ∧ 0 ≤ y ∧ y < 29 then some (29 * y + x) else none

theorem boundary : erased .original = [210, 211, 239, 240] ∧
    erased .reversed = erased .original ∧ erased .raised = [] := by decide

private def edgeValues (z : V → Int) (e : Edge V) :=
  [residual z e, e.weight, e.flow]

private def incidents (z : V → Int) (es : List (Edge V)) (u : V) :=
  es.zipIdx.flatMap fun (e, i) =>
    let link (v : V) (rev : Bool) (len price : Int) :=
      [Int.ofNat u.val, Int.ofNat v.val, Int.ofNat (slot i rev), len, price]
    (if e.src = u then [link e.dst false (-residual z e) (e.weight - e.flow)] else []) ++
    (if e.dst = u then [link e.src true (residual z e) (e.weight + e.flow)] else [])

private def axis (s : Run) (b : Bool) : List (List Int) :=
  let es := rows s b
  let z := posn b
  let pass := es.zipIdx.map fun (e, i) =>
    [Int.ofNat i, Int.ofNat e.src.val, Int.ofNat e.dst.val]
  let forward := (pass.zip es).map fun (ids, e) => ids ++ edgeValues z e
  let links := vertices.vertices.map (incidents z es)
  let offsets := links.scanl (fun n part => n + Int.ofNat part.length) (0 : Int)
  let groups := vertices.vertices.map fun v => number (group s b v)
  let kept := (arcs s b).zipIdx.map fun (a, i) =>
    [Int.ofNat i, Int.ofNat a.source.val, Int.ofNat a.key, number a.left, number a.right, a.capacity]
  [[0, 5, 64]] ++ forward ++ pass.reverse ++ es.map (edgeValues z) ++
    [offsets] ++ links.flatten ++ [groups] ++ kept

def capture (s : Run) : List (List Int) :=
  let vs := vertices.vertices
  let kind : Int := match s with | .original => 0 | .reversed => 1 | .raised => 2
  let input := (tagged s).map fun (r, i) =>
    [Int.ofNat i, Int.ofNat r.start.val, Int.ofNat r.finish.val, r.x, r.y, r.weight]
  let positions := vs.map fun v => [posn false v, posn true v]
  let signs := (rows s true).map fun e => 2 * Pinned.flag e
  let mask (p : V → Bool) := vs.map fun v => bit (p v)
  [[kind], [222, 222, 127, 29, 1], [66, 66]] ++ vs.map pixel ++ input ++
    vs.map physical ++ positions ++
    [(rows s false).map Pinned.slack, (rows s true).map Pinned.slack, signs] ++
    axis s false ++ axis s true ++ [mask (marked s false), mask (marked s true)] ++
    vs.map physical ++ [vs.map fun v => Int.ofNat v.val] ++
    ((vs.drop 4) ++ (vs.take 4)).map physical ++ [mask (both s), erased s]

structure Receipt (s : Run) (pin build : Nat) (trace : List (List Int)) : Prop where
  revision : pin = Pinned.revision
  width : build >>> 256 = 1
  matched : trace = capture s
  root : ∀ v : V, pixel v = [66, 66] ↔ v = 0
  optimal : ∀ b y, energy (rows s b) (posn b) ≤ energy (rows s b) y
  directed : ∀ b v, marked s b v = true → ∀ p : V → Bool, p 0 ≠ p v →
    6 ≤ sum (crossing (posn b) p) (rows s b)
  labels : ∀ (i : Fin 27) (dir : Bool),
    originalSlot s (slot (atIndex s i) dir) = some (slot i.val dir)
  fixed : ∀ v, both s v = true ↔ ∀ x y, Near s false x → Near s true y →
    (x v - x 0, y v - y 0) = (posn false v, posn true v)

theorem recorded (s : Run) (build : Nat) (width : build >>> 256 = 1) :
    Receipt s Pinned.revision build (capture s) :=
  ⟨rfl, width, rfl, anchor, minimal s, fun b v keep =>
    liftCuts (tightRows s b) (by decide : (0 : Int) ≤ 6) (grouping s b)
      (gathered (fun a : Arc V Group => a.source.val) _) (cuts s b v keep),
    alignment s, exactMask s⟩

end Seam
