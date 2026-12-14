import library.binary.Certificates
import library.Certificate

/- The observation library has no parser or registry. A source describes
   all solutions of its equations. A view is a second affine map on the
   source output. Neither contains a candidate certificate. -/
namespace Entalith.Observation
open Binary Core Projection

def bits (n value : Nat) : Vec n := fun i => value.testBit i.val

def matrix (n : Nat) (rows : List Nat) : Matrix rows.length n :=
  fun i => bits n rows[i]

structure Map where
  rows : List Nat
  offset : Nat

def Map.run (p : Map) {n : Nat} (x : Vec n) : Vec p.rows.length :=
  plus (mul (matrix n p.rows) x) (bits _ p.offset)

structure Source where
  epoch : Nat
  branch : Nat
  inputs : Nat
  equations : List Nat
  rhs : Nat
  project : Map

def Source.index (s : Source) : Index s.inputs := ⟨s.branch, Fin.val⟩

def Source.system (s : Source) : System s.equations.length s.inputs s.project.rows.length :=
  ⟨s.index, fun _ _ eq => Fin.ext eq, matrix _ s.equations, bits _ s.rhs,
   matrix _ s.project.rows, bits _ s.project.offset⟩

structure Branch where
  source : Source
  view : Map

structure Witness where
  epoch : Nat
  branch : Nat
  input : Nat
  mix : List Nat

def Witness.data (w : Witness) (s : Source) (outputs : Nat := s.project.rows.length) :
    Factor s.equations.length s.inputs outputs :=
  ⟨⟨w.branch, Fin.val⟩, bits _ w.input, fun i => bits _ (w.mix[i.val]?.getD 0)⟩

/-- A certificate establishes a result for the entire solution set, not
    merely the assignment used to demonstrate that the set is inhabited. -/
def Raw (s : Source) (value : Nat) : Prop :=
  Identified s.index s.system ∧ Unique s.system.feasible s.system.output (bits _ value)

def accepts (s : Source) (value : Nat) (w : Witness) : Bool :=
  (w.epoch == s.epoch && w.mix.length == s.project.rows.length) &&
    (factor s.index (bits _ value)).check s.system (w.data s)

theorem certified (s : Source) (value : Nat) (w : Witness) (ok : accepts s value w = true) :
    Raw s value :=
  certify _ _ _ (factor s.index (bits _ value)) s.system (w.data s)
    (Bool.and_eq_true_iff.mp ok).2

/-- Transport an agreement through a deterministic view. The relation
    preserves the assignment, so it does not create feasible worlds. -/
theorem transport {X Y Z : Type} (valid : X → Prop) (f : X → Y) (g : Y → Z)
    (a : Y) (z : Z) (h : Unique valid f a) (maps : g a = z) :
    Unique valid (fun x => g (f x)) z := by
  refine ⟨h.1, bridge_sound (r := Eq) ?_ h.2⟩
  refine ⟨fun x hx => ⟨x, hx, rfl⟩, ?_⟩
  intro x y eq hy
  subst y
  exact (congrArg g hy).trans maps

def Aligned (epoch width answer : Nat) (b : Branch) : Prop :=
  b.source.epoch = epoch ∧ b.view.rows.length = width ∧
  Unique b.source.system.feasible (fun x => b.view.run (b.source.system.output x))
    (bits _ answer)

def maps (epoch width answer : Nat) (s : Source) (p : Map) (value : Nat) : Bool :=
  (s.epoch == epoch && p.rows.length == width) &&
    same (p.run (bits s.project.rows.length value)) (bits _ answer)

theorem observe (epoch width answer : Nat) (s : Source) (p : Map) (value : Nat)
    (raw : Raw s value) (ok : maps epoch width answer s p value = true) :
    Aligned epoch width answer ⟨s, p⟩ := by
  obtain ⟨tag, eq⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨time, size⟩ := Bool.and_eq_true_iff.mp tag
  exact ⟨Nat.eq_of_beq_eq_true time, Nat.eq_of_beq_eq_true size,
    transport _ _ p.run _ _ raw.2 (equal eq)⟩

/-- A sample chooses one of the declared interpretations and an assignment
    of that interpretation's width. No uniform input width is required. -/
structure Sample where
  branch : Branch
  input : Vec branch.source.inputs

def permitted (epoch : Nat) (branches : List Branch) (x : Sample) : Prop :=
  x.branch ∈ branches ∧ x.branch.source.epoch = epoch ∧
    x.branch.source.system.feasible x.input

def read (x : Sample) : Nat → Bool :=
  let out := x.branch.view.run (x.branch.source.system.output x.input)
  fun i => if h : i < x.branch.view.rows.length then out ⟨i, h⟩ else false

/-- Independent of proof strategy, intermediate values and witnesses.
    Existence is part of the conclusion. Coverage here refers to the
    declared alternatives, with no implicit claim about a physical sensor. -/
def Contract (epoch width answer : Nat) (branches : List Branch) : Prop :=
  Unique (permitted epoch branches) (fun x (i : Fin width) => read x i.val) (bits width answer)

/-- A contradiction is evidence about a particular branch. It provides
    no witness and no answer. -/
def Vacant (epoch width : Nat) (b : Branch) : Prop :=
  b.source.epoch = epoch ∧ b.view.rows.length = width ∧
  ¬ ExistsIn b.source.system.feasible

def refutes (epoch width : Nat) (b : Branch) (stamp rows : Nat) : Bool :=
  (b.source.epoch == epoch && b.view.rows.length == width && stamp == epoch) &&
  (Binary.contradiction b.source.index).check b.source.system
    ⟨b.source.index, bits _ rows⟩

theorem refuted (epoch width : Nat) (b : Branch) (stamp rows : Nat)
    (ok : refutes epoch width b stamp rows = true) : Vacant epoch width b := by
  obtain ⟨tags, valid⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨time, size⟩ := Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp tags).1
  have result := certify _ _ _ (Binary.contradiction b.source.index) b.source.system
    ⟨b.source.index, bits _ rows⟩ valid
  exact ⟨Nat.eq_of_beq_eq_true time, Nat.eq_of_beq_eq_true size, result.2⟩

/-- The Boolean index records whether the union is inhabited. Each
    branch has either a feasible agreement or a proof of impossibility.
    The presence condition is proved in both directions. -/
def Covered (epoch width answer : Nat) (branches : List Branch) (live : Bool) : Prop :=
  (live = true ↔ ExistsIn (permitted epoch branches)) ∧
  ∀ b, b ∈ branches → Aligned epoch width answer b ∨ Vacant epoch width b

theorem nil (epoch width answer : Nat) : Covered epoch width answer [] false := by
  refine ⟨⟨(fun h => nomatch h), ?_⟩, fun _ h => nomatch h⟩
  rintro ⟨_, h, _⟩
  nomatch h

theorem cons (epoch width answer : Nat) (b : Branch) (rest : List Branch) {live : Bool}
    (hb : Aligned epoch width answer b) (hr : Covered epoch width answer rest live) :
    Covered epoch width answer (b :: rest) true := by
  obtain ⟨x, hx⟩ := hb.2.2.1
  refine ⟨⟨fun _ => ⟨⟨b, x⟩, .head _, hb.1, hx⟩, fun _ => rfl⟩, ?_⟩
  intro other member
  rcases List.mem_cons.mp member with rfl | tail
  · exact .inl hb
  · exact hr.2 other tail

theorem consVacant (epoch width answer : Nat) (b : Branch) (rest : List Branch) {live : Bool}
    (hb : Vacant epoch width b) (hr : Covered epoch width answer rest live) :
    Covered epoch width answer (b :: rest) live := by
  refine ⟨⟨?_, ?_⟩, ?_⟩
  · intro yes
    obtain ⟨x, mem, valid⟩ := hr.1.mp yes
    exact ⟨x, .tail _ mem, valid⟩
  · rintro ⟨x, member, valid⟩
    rcases List.mem_cons.mp member with rfl | tail
    · exact False.elim (hb.2.2 ⟨x.input, valid.2⟩)
    · exact hr.1.mpr ⟨x, tail, valid⟩
  · intro other member
    rcases List.mem_cons.mp member with rfl | tail
    · exact .inr hb
    · exact hr.2 other tail

theorem noAnswer (epoch width answer : Nat) (branches : List Branch)
    (proof : Covered epoch width answer branches false) :
    ¬ Contract epoch width answer branches := by
  intro h
  have eq := proof.1.mpr h.1
  nomatch eq

theorem agree (epoch width answer : Nat) (head : Branch) (tail : List Branch)
    (proof : Covered epoch width answer (head :: tail) true) :
    Contract epoch width answer (head :: tail) := by
  refine ⟨proof.1.mp rfl, ?_⟩
  intro sample hs _
  rcases proof.2 sample.branch hs.1 with present | absent
  · obtain ⟨_, size, _, sameOutput⟩ := present
    have eq := sameOutput sample.input hs.2.2 trivial
    funext i
    have lt : i.val < sample.branch.view.rows.length := size.symm ▸ i.isLt
    exact (dite_eq_left lt).trans (congrFun eq ⟨i.val, lt⟩)
  · exact False.elim (absent.2.2 ⟨sample.input, hs.2.2⟩)

end Entalith.Observation
