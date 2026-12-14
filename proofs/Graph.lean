import Entalith
import review.Graph
import adapters.qristal.Flow

namespace Graph
open Qristal.GraphFace Entalith.Core Entalith.Flow

section Transfer

variable {V : Type} (es : List (Edge V)) (z : V → Int)

def gapClaim : Claim (V → Int) where
  domain _ := True
  assumes _ := feasible es z ∧ balanced es
  guarantees h := energy es (shifted z h) - energy es z = excess es z h

theorem gapHolds : Holds (gapClaim es z) :=
  fun h _ ok => exact_gap es z h ok.1 ok.2

def optimum : Claim (V → Int) where
  domain _ := True
  assumes _ := feasible es z ∧ balanced es
  guarantees y := energy es z ≤ energy es y

theorem optimumHolds : Holds (optimum es z) :=
  fun y _ ok => optimal es z y ok.1 ok.2

def byShift [DecidableEq V] : Claim (V → Int) where
  domain _ := True
  assumes _ := feasible es z ∧ ∀ v, net es v = 0
  guarantees h := energy es z ≤ energy es (shifted z h)

theorem shiftBridge [DecidableEq V] (vs : List V) (nd : vs.Nodup) (allV : ∀ v, v ∈ vs) :
    Bridge (byShift es z) (optimum es z) (fun h y => y = shifted z h) := by
  constructor
  · intro h ok
    exact ⟨shifted z h, ⟨trivial, ok.2.1, zero_net_balanced es vs nd allV ok.2.2⟩, rfl⟩
  · rintro h _ rfl bound
    exact bound

end Transfer

def Feasible : Prop := feasible cycle zero
def ZeroFlow : Prop := ∀ v, net cycle v = 0

theorem tightCycle : Feasible := by
  intro e he
  simp only [cycle, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl <;> unfold tight <;> decide

theorem circulation : ZeroFlow := by
  intro v
  cases v <;> decide

theorem minimum (tightness : Feasible) (flow : ZeroFlow) : Minimum := by
  have nd : [false, true].Nodup := by decide
  have allV : ∀ v : Bool, v ∈ [false, true] := by intro v; cases v <;> decide
  have b := shiftBridge cycle zero _ nd allV
  have optimality := bridge_sound b (optimumHolds cycle zero)
  have balance := zero_net_balanced cycle _ nd allV flow
  exact fun h => ⟨optimality h trivial ⟨tightness, flow⟩,
    gapHolds cycle zero h trivial ⟨tightness, balance⟩⟩

theorem refuteChanged : ¬ ChangedMinimum := by
  intro h
  exact (by decide : ¬ energy changed zero ≤
    energy changed (shifted zero (fun v => if v then 1 else 0))) (h _).1

end Graph
