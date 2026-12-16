import experiments.callers.Directed

/- The four-vertex invocation in axis.rs. The two axes share row order
   and coordinates. Only the second axis needs a nonzero dual. -/
namespace Pinned
open Directed Qristal.GraphFace Entalith.Flow

inductive V where
  | origin | near | bridge | tip
  deriving DecidableEq

open V

def points : Enumeration V :=
  ⟨[origin, near, bridge, tip], by decide, fun v => by cases v <;> simp⟩

def index : V → Int
  | origin => 0
  | near => 1
  | bridge => 2
  | tip => 3

def posn (second : Bool) : V → Int
  | origin => 0
  | near => if second then 0 else 1
  | bridge => if second then 1 else 0
  | tip => 1

def group : V → V
  | near => origin
  | x => x

def link (b : Bool) : Edge V := ⟨origin, near, if b then 0 else 1, 8, 0⟩
def direct (b : Bool) : Edge V := ⟨origin, bridge, if b then 1 else 0, 3, 0⟩
def indirect (b : Bool) : Edge V := ⟨near, bridge, if b then 1 else -1, 3, 0⟩
def strong (b : Bool) : Edge V := ⟨origin, tip, 1, 6, if b then -1 else 0⟩
def weak (b : Bool) : Edge V := ⟨origin, tip, if b then 0 else 1, 1, if b then 1 else 0⟩

def rows (b : Bool) := [link b, direct b, indirect b, strong b, weak b]

theorem tightRows (b : Bool) : feasible (rows b) (posn b) := by
  unfold feasible rows
  simp only [List.forall_mem_cons]
  unfold tight
  cases b <;> decide

theorem grouping (b : Bool) : Groups (rows b) (posn b) 6 group := by
  have fw : Reach (rows b) (posn b) 6 origin near :=
    .forward (link b) (.head _) (by cases b <;> decide) (by cases b <;> decide)
  have bw : Reach (rows b) (posn b) 6 near origin :=
    .backward (link b) (.head _) (by cases b <;> decide) (by cases b <;> decide)
  intro v
  cases v
  · exact ⟨.stay _, .stay _⟩
  · exact ⟨bw, fw⟩
  · exact ⟨.stay _, .stay _⟩
  · exact ⟨.stay _, .stay _⟩

def shipment (b : Bool) (side endFlow : Int) : List (Ticket V) :=
  [⟨link b, 0⟩, ⟨direct b, side⟩, ⟨indirect b, side⟩, ⟨strong b, endFlow⟩, ⟨weak b, 0⟩]

/-- Positions inside the first group need only the expensive paths.
    Bridge needs flow on BOTH rows of price three. Tip has capacity six
    in both directions on the first axis only. -/
def marked (b : Bool) (v : V) : Bool := match v with
  | tip => !b
  | _ => true

def sent (b : Bool) (v : V) (reverse : Bool) :=
  let sign : Int := if reverse then -1 else 1
  match v with
  | bridge => shipment b (3 * sign) 0
  | tip => shipment b 0 (6 * sign)
  | _ => shipment b 0 0

theorem routes (b : Bool) (v : V) (keep : marked b v = true) (rev : Bool) :
    Sends (rows b) (posn b) 6 group (if rev then v else origin)
      (if rev then origin else v) (sent b v rev) := by
  constructor
  · cases v <;> rfl
  · cases v <;> cases b <;> cases rev <;> try contradiction
    all_goals
      simp only [sent, shipment, List.forall_mem_cons]
      unfold fits
      decide
  · apply (circulation (V := V)).sound _ points
    cases v <;> cases b <;> cases rev <;> rfl

theorem stable (b : Bool) (v : V) (keep : marked b v = true) (y : V → Int)
    (bound : energy (rows b) y ≤ energy (rows b) (posn b) + 5) :
    y v - y origin = posn b v - posn b origin := by
  have flow : balanced (rows b) := (circulation (V := V)).sound _ points (by cases b <;> rfl)
  exact fixed (tightRows b) flow (grouping b) (routes b v keep false) (routes b v keep true)
    y (by omega)

def both (v : V) := marked false v && marked true v

theorem pair (v : V) (keep : both v = true) (x y : V → Int)
    (u : energy (rows false) x ≤ energy (rows false) (posn false) + 5)
    (w : energy (rows true) y ≤ energy (rows true) (posn true) + 5) :
    (x v - x origin, y v - y origin) = (posn false v, posn true v) := by
  obtain ⟨a, b⟩ := Bool.and_eq_true_iff.mp keep
  rw [stable false v a x u, stable true v b y w]
  simp only [posn, Int.sub_zero]

def move : V → Int
  | tip => 0
  | v => posn true v

theorem notEverywhere :
    energy (rows true) move = energy (rows true) (posn true) + 5 ∧
    move tip - move origin ≠ posn true tip - posn true origin := by decide

/-- Include the raw row inputs, returned positions, encoded dual, exact
    signed rows and all three masks. Order and multiplicity are observed. -/
def slack {α : Type} (e : Edge α) : Int := e.weight - if e.flow < 0 then -e.flow else e.flow
def flag {α : Type} (e : Edge α) : Int := if e.flow < 0 then 1 else 0

theorem aligned :
    (rows false).map (fun e => (e.src, e.dst, e.weight)) =
    (rows true).map (fun e => (e.src, e.dst, e.weight)) := rfl

theorem restore {α : Type} (e : Edge α) :
    (if flag e = 1 then -(e.weight - slack e) else e.weight - slack e) = e.flow := by
  unfold flag slack
  split <;> split <;> omega

def axis (b : Bool) := (rows b).map fun e =>
  [residual (posn b) e, e.weight, e.flow]

def capture : List (List Int) :=
  let paired := (rows false).zip (rows true)
  let edges := paired.map fun (u, v) => [index u.src, index u.dst, u.jump, v.jump, u.weight]
  let addresses := points.vertices.map fun v => [posn false v, posn true v]
  let signs := paired.map fun (u, v) => flag u + 2 * flag v
  let mask (f : V → Bool) := points.vertices.map fun v => bit (f v)
  [[index origin, 5, 64]] ++ edges ++ addresses ++
    [(rows false).map slack, (rows true).map slack, signs] ++ axis false ++ axis true ++
    [mask (marked false), mask (marked true), mask both]

theorem minimal (b : Bool) (y : V → Int) :
    energy (rows b) (posn b) ≤ energy (rows b) y :=
  optimal _ _ _ (tightRows b) ((circulation (V := V)).sound _ points (by cases b <;> rfl))

theorem cuts (b : Bool) (v : V) (keep : marked b v = true) (p : V → Bool)
    (separated : p origin ≠ p v) : 6 ≤ sum (crossing (posn b) p) (rows b) := by
  cases h : p origin <;> cases j : p v
  · exact False.elim (separated (h.trans j.symm))
  · exact direction (tightRows b) (grouping b) (routes b v keep false) p h j
  · exact direction (tightRows b) (grouping b) (routes b v keep true) p j h
  · exact False.elim (separated (h.trans j.symm))

def Checked (trace : List (List Int)) : Prop :=
  trace = capture ∧
  (∀ b, feasible (rows b) (posn b) ∧ balanced (rows b)) ∧
  (∀ b y, energy (rows b) (posn b) ≤ energy (rows b) y) ∧
  (∀ b v, marked b v = true → ∀ p : V → Bool, p origin ≠ p v →
    6 ≤ sum (crossing (posn b) p) (rows b)) ∧
  ∀ v, both v = true → ∀ x y,
    energy (rows false) x ≤ energy (rows false) (posn false) + 5 →
    energy (rows true) y ≤ energy (rows true) (posn true) + 5 →
    (x v - x origin, y v - y origin) = (posn false v, posn true v)

theorem actual : Checked capture :=
  ⟨rfl, fun b => ⟨tightRows b, (circulation (V := V)).sound _ points (by cases b <;> rfl)⟩,
    minimal, cuts, pair⟩

def revision := 0x132a1f7aeb52f8fdc4203a1220038c009104d770a

/-- A binary digest identifies the observed build. Its provenance still
    rests on capture, independently of this integer proof. -/
structure Receipt (pin build : Nat) (trace : List (List Int)) : Prop where
  version : pin = revision
  width : build >>> 256 = 1
  verified : Checked trace

theorem recorded (build : Nat) (width : build >>> 256 = 1) : Receipt revision build capture :=
  ⟨rfl, width, actual⟩

end Pinned
