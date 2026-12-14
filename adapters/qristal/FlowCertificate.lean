import adapters.qristal.Flow
import Entalith.Core.Rule

namespace Entalith.Flow
open Qristal.GraphFace Core

/-- The vertex enumeration itself carries both coverage and nonduplication. -/
structure Enumeration (V : Type) where
  vertices : List V
  distinct : vertices.Nodup
  covers : ∀ v, v ∈ vertices

variable {V : Type} [DecidableEq V]

def circulation : Checker (List (Edge V)) (Enumeration V) balanced where
  check es w := w.vertices.all (fun v => decide (net es v = 0))
  sound es w ok := by
    apply zero_net_balanced es w.vertices w.distinct w.covers
    intro v
    exact of_decide_eq_true (List.all_eq_true.mp ok v (w.covers v))

end Entalith.Flow
