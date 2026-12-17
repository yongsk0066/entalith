import library.binary.Sample

namespace Application
open Entalith Binary Observation

export Entalith.Observation.Probe (sample display fits valid)

/-- Supply two explicit witnesses. The epoch, equations and both projections
    for each witness are recomputed under the selected question. -/
def disagrees (epoch width : Nat) (bs : List Branch) (left right : Nat) : Bool :=
  match bs with
  | [b] =>
    let x := sample b left
    let y := sample b right
    fits epoch x && fits epoch y && !(same (display width x) (display width y))
  | _ => false

theorem conflict (epoch width : Nat) (bs : List Branch) (left right : Nat)
    (ok : disagrees epoch width bs left right = true) :
    ∀ answer, ¬ Contract epoch width answer bs := by
  match bs with
  | [] | _ :: _ :: _ => contradiction
  | [b] =>
    have ⟨valids, differs⟩ := Bool.and_eq_true_iff.mp ok
    have ⟨x, y⟩ := Bool.and_eq_true_iff.mp valids
    intro answer result
    have a : display width (sample b left) = bits width answer :=
      result.2 _ (valid x) trivial
    have c : display width (sample b right) = bits width answer :=
      result.2 _ (valid y) trivial
    rw [a, c, same_self] at differs
    contradiction

end Application
