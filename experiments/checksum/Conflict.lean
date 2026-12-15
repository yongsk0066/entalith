import library.binary.Observation

/- A negative result for the observation judgment. The checker uses two
   assignments to the first branch and knows nothing about checksums. -/
namespace FieldConflict
open Entalith Entalith.Observation

private def feasible (b : Branch) (x : Nat) : Bool :=
  let s := b.source.system
  Binary.same (Binary.mul s.a (bits _ x)) s.b

private def sample (b : Branch) (x : Nat) : Sample := ⟨b, bits _ x⟩

private def reading (width : Nat) (b : Branch) (x : Nat) : Binary.Vec width :=
  fun i => Observation.read (sample b x) i.val

def differs (epoch width : Nat) (bs : List Branch) (x y : Nat) : Bool :=
  match bs with
  | [] => false
  | b :: _ =>
    (b.source.epoch == epoch && b.view.rows.length == width) &&
    (feasible b x && feasible b y) &&
    !Binary.same (reading width b x) (reading width b y)

/-- Two allowed samples with different observations refute every proposed
    answer. A failure of a particular proof script is no such witness. -/
theorem refute (epoch width : Nat) (bs : List Branch) (x y : Nat)
    (ok : differs epoch width bs x y = true) (answer : Nat) :
    ¬ Contract epoch width answer bs := by
  cases bs with
  | nil => contradiction
  | cons b rest =>
    obtain ⟨both, change⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨shape, allowed⟩ := Bool.and_eq_true_iff.mp both
    have time := Nat.eq_of_beq_eq_true (Bool.and_eq_true_iff.mp shape).1
    obtain ⟨hx, hy⟩ := Bool.and_eq_true_iff.mp allowed
    have left : permitted epoch (b :: rest) (sample b x) := ⟨.head _, time, Binary.equal hx⟩
    have right : permitted epoch (b :: rest) (sample b y) := ⟨.head _, time, Binary.equal hy⟩
    intro result
    have same : reading width b x = reading width b y :=
      (result.2 _ left trivial).trans (result.2 _ right trivial).symm
    rw [same, Binary.same_self] at change
    contradiction

end FieldConflict
