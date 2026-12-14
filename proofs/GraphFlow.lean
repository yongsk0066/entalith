import review.GraphFlow
import proofs.Graph
import adapters.qristal.FlowCertificate
import library.Certificate

namespace Graph
open Entalith Qristal.GraphFace

abbrev Vertices := Flow.Enumeration Bool

def allVertices : Vertices :=
  ⟨[false, true], by decide, by intro v; cases v <;> decide⟩

def test : Core.Checker Edges Vertices balanceLaw := Flow.circulation
def NetOK : Prop := test.check cycle allVertices = true

theorem checked : NetOK := rfl

theorem fromBalance (tightness : Feasible) (flow : Balanced) : Minimum :=
  fun h => ⟨optimal cycle zero (shifted zero h) tightness flow,
    exact_gap cycle zero h tightness flow⟩

-- A single edge stays tight but carries a nonzero net at both ends.
def broken : Edges := [⟨false, true, -1, 2, 2⟩]

theorem unbalanced :
    feasible broken zero ∧ test.check broken allVertices = false ∧
    energy broken (shifted zero (fun v => if v then -1 else 0)) < energy broken zero := by
  refine ⟨?_, rfl, by decide⟩
  intro e he
  simp only [broken, List.mem_singleton] at he
  subst e
  unfold tight
  decide

end Graph
