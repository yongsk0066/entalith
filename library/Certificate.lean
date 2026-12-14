import Entalith.Core.Rule

namespace Entalith

/-- An importable reconstruction theorem at concrete data and witness types.
    The check remains a premise after all six data arguments have been fixed. -/
theorem certify (X W : Type) (spec : X → Prop) (checker : Core.Checker X W spec)
    (x : X) (w : W) (accepted : checker.check x w = true) : spec x :=
  (checker.rule x w).rebuild accepted

end Entalith
