import GraphFace

namespace Graph
open Qristal.GraphFace

-- Two active edges carry a nonzero circulation. The residual is one on each.
def cycle : List (Edge Bool) := [⟨false, true, -1, 2, 2⟩, ⟨true, false, -1, 2, 2⟩]
def zero (_ : Bool) : Int := 0

def Minimum : Prop := ∀ h : Bool → Int,
  energy cycle zero ≤ energy cycle (shifted zero h) ∧
  energy cycle (shifted zero h) - energy cycle zero = excess cycle zero h

-- The same zero coordinates are not optimal for this graph.
def changed : List (Edge Bool) := [⟨false, true, 1, 2, 0⟩]
def ChangedMinimum : Prop := ∀ h : Bool → Int,
  energy changed zero ≤ energy changed (shifted zero h) ∧
  energy changed (shifted zero h) - energy changed zero = excess changed zero h

end Graph
