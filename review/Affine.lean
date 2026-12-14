import library.binary.Certificates

namespace Affine
open Entalith Binary

abbrev Subject := System 2 3 2

def bits {n : Nat} (x : Nat) : Vec n := fun i => x.testBit i.val
def rows (x y : Nat) : Matrix 2 3 := fun i => if i.val = 0 then bits x else bits y

/-- In column order 0,1,2 both 100 and 011 solve the equations.
    The two outputs are x0 XOR x2 XOR 1 and x1 XOR x2. -/
def fixed : Subject where
  index := ⟨17, Fin.val⟩
  distinct _ _ eq := Fin.ext eq
  a := rows 3 6
  b := bits 1
  f := rows 5 6
  offset := bits 1

/-- Repeat the equations, expose x0 XOR 1 and x2, and distinguish the two assignments. -/
def split : Subject :=
  {fixed with index := ⟨18, Fin.val⟩, f := rows 1 4}

/-- Equal left sides, unequal right sides. Both output rows are still row combinations. -/
def empty : Subject :=
  {fixed with index := ⟨19, Fin.val⟩, a := rows 3 3, f := rows 3 3}

-- The expected labels come from the challenge, independently of the
-- matrices and candidate witnesses.
def columns (branch : Nat) : Index 3 := ⟨branch, Fin.val⟩

def uniqueOutput (s : Subject) :=
  Identified (columns 17) s ∧ Projection.Unique s.feasible s.output zero
def twoOutputs (s : Subject) :=
  Identified (columns 18) s ∧ Projection.Conflict s.feasible s.output
def noInput (s : Subject) :=
  Identified (columns 19) s ∧ ¬ Projection.ExistsIn s.feasible

def Fixed : Prop := uniqueOutput fixed
def Split : Prop := twoOutputs split
def Empty : Prop := noInput empty

end Affine
