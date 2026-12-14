import library.binary.Linear
import library.Projection

namespace Entalith.Binary
open Core Projection

/-- A column has a stable identifier at a particular position in a branch. -/
structure Index (n : Nat) where
  branch : Nat
  column : Fin n → Nat

structure System (m n k : Nat) where
  index : Index n
  distinct : ∀ i j, index.column i = index.column j → i = j
  a : Matrix m n
  b : Vec m
  f : Matrix k n
  offset : Vec k

structure Factor (m n k : Nat) where
  index : Index n
  witness : Vec n
  mix : Matrix k m

structure Direction (n : Nat) where
  index : Index n
  witness : Vec n
  delta : Vec n

structure Contradiction (m n : Nat) where
  index : Index n
  rows : Vec m

variable {m n k : Nat}

def matchesIndex (s w : Index n) : Bool :=
  (s.branch == w.branch) && Finite.all (fun i => s.column i == w.column i)

theorem index_eq {s w : Index n} (ok : matchesIndex s w = true) : s = w := by
  obtain ⟨hb, hc⟩ := Bool.and_eq_true_iff.mp ok
  have branch : s.branch = w.branch := Nat.eq_of_beq_eq_true hb
  have columns : s.column = w.column :=
    funext fun i => Nat.eq_of_beq_eq_true (Finite.of_all hc i)
  cases s; cases w
  cases branch; cases columns; rfl

def System.feasible (s : System m n k) (x : Vec n) : Prop := mul s.a x = s.b
def System.output (s : System m n k) (x : Vec n) : Vec k := plus (mul s.f x) s.offset

def checkFactor (s : System m n k) (p : Vec k) (w : Factor m n k) : Bool :=
  matchesIndex s.index w.index &&
  same (mul s.a w.witness) s.b &&
  Finite.all (fun i => same (s.f i) (compose w.mix s.a i)) &&
  same (plus (mul w.mix s.b) s.offset) p

def checkDirection (s : System m n k) (w : Direction n) : Bool :=
  matchesIndex s.index w.index &&
  same (mul s.a w.witness) s.b &&
  same (mul s.a w.delta) zero &&
  !same (mul s.f w.delta) zero

def checkContradiction (s : System m n k) (w : Contradiction m n) : Bool :=
  matchesIndex s.index w.index &&
  same (combine w.rows s.a) zero &&
  dot w.rows s.b

/-- Accepted witnesses are tied to the branch and column ordering as well as
    the equations. The independent mathematical conclusion forgets the witness. -/
theorem factor_sound (s : System m n k) (p : Vec k) (w : Factor m n k)
    (ok : checkFactor s p w = true) :
    s.index = w.index ∧ Unique s.feasible s.output p := by
  obtain ⟨ab, ans⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨a, rows⟩ := Bool.and_eq_true_iff.mp ab
  obtain ⟨idx, witness⟩ := Bool.and_eq_true_iff.mp a
  have eq : s.f = compose w.mix s.a := funext fun i => equal (Finite.of_all rows i)
  refine ⟨index_eq idx, ⟨w.witness, equal witness⟩, ?_⟩
  intro x hx _
  change s.output x = p
  change mul s.a x = s.b at hx
  rw [System.output, eq, mul_compose, hx]
  exact equal ans

theorem direction_sound (s : System m n k) (w : Direction n)
    (ok : checkDirection s w = true) :
    s.index = w.index ∧ Conflict s.feasible s.output := by
  obtain ⟨ab, diff⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨a, kernel⟩ := Bool.and_eq_true_iff.mp ab
  obtain ⟨idx, witness⟩ := Bool.and_eq_true_iff.mp a
  refine ⟨index_eq idx, w.witness, plus w.witness w.delta, equal witness, ?_, ?_⟩
  · rw [System.feasible, mul_plus, equal kernel, plus_zero, equal witness]
  · intro collision
    have h : mul s.f w.witness = mul s.f (plus w.witness w.delta) := plus_cancel collision
    rw [mul_plus] at h
    rw [zero_of_plus h, same_self] at diff
    cases diff

theorem contradiction_sound (s : System m n k) (w : Contradiction m n)
    (ok : checkContradiction s w = true) :
    s.index = w.index ∧ ¬ ExistsIn s.feasible := by
  obtain ⟨a, one⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨idx, rows⟩ := Bool.and_eq_true_iff.mp a
  refine ⟨index_eq idx, ?_⟩
  rintro ⟨x, hx⟩
  change mul s.a x = s.b at hx
  rw [← hx, ← dot_combine, equal rows, dot_zero] at one
  cases one

/-- A reviewed branch and ordered column names determine the positions
    unambiguously. This statement does not mention the proposed witness. -/
def Identified (expected : Index n) (s : System m n k) : Prop :=
  s.index.branch = expected.branch ∧
  ∀ i j, s.index.column i = expected.column j ↔ i = j

/-- Keep the public index in the conclusion. Matching the system to the
    witness alone would allow both to be relabeled together. -/
def indexed {W : Type} (expected : Index n) (index : W → Index n)
    (spec : System m n k → Prop) (test : System m n k → W → Bool)
    (sound : ∀ s w, test s w = true → s.index = index w ∧ spec s) :
    Checker (System m n k) W (fun s => Identified expected s ∧ spec s) where
  check s w := matchesIndex expected (index w) && test s w
  sound s w ok := by
    obtain ⟨pinned, accepted⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨sameIndex, result⟩ := sound s w accepted
    have identity := (index_eq pinned).trans sameIndex.symm
    refine ⟨?_, result⟩
    rw [identity]
    exact ⟨rfl, fun i j => ⟨s.distinct i j, congrArg s.index.column⟩⟩

def factor (expected : Index n) (p : Vec k) : Checker (System m n k) (Factor m n k)
    (fun s => Identified expected s ∧ Unique s.feasible s.output p) :=
  indexed expected Factor.index _ (fun s => checkFactor s p) (fun s => factor_sound s p)

def direction (expected : Index n) : Checker (System m n k) (Direction n)
    (fun s => Identified expected s ∧ Conflict s.feasible s.output) :=
  indexed expected Direction.index _ checkDirection direction_sound

def contradiction (expected : Index n) : Checker (System m n k) (Contradiction m n)
    (fun s => Identified expected s ∧ ¬ ExistsIn s.feasible) :=
  indexed expected Contradiction.index _ checkContradiction contradiction_sound

end Entalith.Binary
