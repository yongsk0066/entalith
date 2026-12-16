import experiments.callers.Chart
import experiments.application.Reading

/- Two independent uses of a reading. The producer cannot supply a verdict.
   A positive use requires its whole checked contract. A refutation requires
   two checked inputs with different public readings. -/
namespace Application
open Entalith Binary Observation

/-- The chart packs 44 consecutive bytes, most significant first. Extract
    the high nibbles at indices 16, 13 and 14 in the declared column order. -/
def columns (words : Nat) : Nat :=
  Chart.suffix words + 16 * ((words / 2^244) % 16) + 256 * ((words / 2^236) % 16)

def fitsChart (h : Chart.Hit) (epoch : Nat) (bs : List Branch) : Bool :=
  match bs with
  | [b] =>
    let x := sample b (columns h.words)
    b.source.inputs == 12 && fits epoch x &&
      same (display 4 x) (bits 4 (Chart.suffix h.words))
  | _ => false

structure Recovery (s : Chart.Input) (h : Chart.Hit) (epoch answer : Nat)
    (bs : List Branch) : Prop where
  hit : Chart.Joined s h
  guarantee : Contract epoch 4 answer bs
  compatible : ∃ b, bs = [b] ∧ b.source.inputs = 12 ∧ permitted epoch bs (sample b (columns h.words))
  suffix : bits 4 (h.payload % 16) = bits 4 answer

theorem recover (s : Chart.Input) (h : Chart.Hit) (epoch answer : Nat) (bs : List Branch)
    (hit : Chart.Joined s h) (contract : Contract epoch 4 answer bs)
    (ok : fitsChart h epoch bs = true) : Recovery s h epoch answer bs := by
  match bs with
  | [] | _ :: _ :: _ => contradiction
  | [b] =>
    have ⟨checks, aligned⟩ := Bool.and_eq_true_iff.mp ok
    have pass : permitted epoch [b] (sample b (columns h.words)) :=
      valid (Bool.and_eq_true_iff.mp checks).2
    refine ⟨hit, contract, ⟨b, rfl, Nat.eq_of_beq_eq_true (Bool.and_eq_true_iff.mp checks).1, pass⟩, ?_⟩
    rw [← hit.suffix_eq]
    exact (Binary.equal aligned).symm.trans (contract.2 _ pass trivial)

end Application
