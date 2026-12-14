/- Also compiled unchanged in the isolated Loom study. -/
namespace Bounded

abbrev Result := Except Int (Int × Int)

def proposed (x : Fin 4) (up : Bool) : Int :=
  if up then (x.val : Int) + 1 else (x.val : Int) - 1

/-- Success exposes both the returned value and the new state.
    Failure exposes only the attempted value. -/
def run (x : Fin 4) (up : Bool) : Result :=
  let y := proposed x up
  if y < 0 ∨ 3 < y then .error y else .ok (y, y)

def success (x : Fin 4) (up : Bool) (value state : Int) : Prop :=
  value = proposed x up ∧ state = value ∧ 0 ≤ state ∧ state ≤ 3

def failure (allow : Bool) (x : Fin 4) (up : Bool) (error : Int) : Prop :=
  allow = true ∧ error = proposed x up ∧ (error = -1 ∨ error = 4)

def accepts (allow : Bool) (x : Fin 4) (up : Bool) : Result → Prop
  | .ok (v, s) => success x up v s
  | .error e => failure allow x up e

def Contract (allow : Bool) : Prop :=
  ∀ (x : Fin 4) (up : Bool), accepts allow x up (run x up)

def Valid : Prop := Contract true
def NoError : Prop := Contract false

end Bounded
