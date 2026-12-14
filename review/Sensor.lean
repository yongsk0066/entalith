import library.Projection

namespace Sensor

-- A reading of 42 has absolute error at most one. The published result is
-- a threshold bit. Several physical values remain possible.
def plausible (x : Nat) := 41 ≤ x ∧ x ≤ 43
def alarm (x : Nat) := decide (40 ≤ x)
def Status : Prop := (∃ x, plausible x) ∧ ∀ x, plausible x → alarm x = true

end Sensor
