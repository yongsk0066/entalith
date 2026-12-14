import library.binary.Observation

/- Factor the public observation directly. The intermediate projection
   may vary between feasible inputs. -/
namespace Entalith.Observation
open Binary Core Projection

def Branch.observed (b : Branch) :
    System b.source.equations.length b.source.inputs b.view.rows.length :=
  let s := b.source.system
  let g := matrix b.source.project.rows.length b.view.rows
  ⟨s.index, s.distinct, s.a, s.b, compose g s.f,
   plus (mul g s.offset) (bits _ b.view.offset)⟩

theorem Branch.observed_output (b : Branch) (x : Vec b.source.inputs) :
    b.observed.output x = b.view.run (b.source.system.output x) := by
  let g := matrix b.source.project.rows.length b.view.rows
  let c := bits b.view.rows.length b.view.offset
  let s := b.source.system
  change plus (mul (compose g s.f) x) (plus (mul g s.offset) c) =
    plus (mul g (plus (mul s.f x) s.offset)) c
  rw [mul_compose, mul_plus]
  funext i
  exact (Bool.xor_assoc _ _ _).symm

def acceptsView (epoch width answer : Nat) (b : Branch) (w : Witness) : Bool :=
  ((b.source.epoch == epoch && b.view.rows.length == width) &&
   (w.epoch == epoch && w.mix.length == width)) &&
  (factor b.source.index (bits _ answer)).check b.observed (w.data b.source b.view.rows.length)

/-- Both proof routes establish exactly the same intermediate judgment.
    In particular the checker still needs a feasible assignment. -/
theorem certifiedView (epoch width answer : Nat) (b : Branch) (w : Witness)
    (ok : acceptsView epoch width answer b w = true) :
    Aligned epoch width answer b := by
  obtain ⟨tags, valid⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨stamp, size⟩ := Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp tags).1
  have checked := certify _ _ _ (factor b.source.index (bits _ answer))
    b.observed (w.data b.source b.view.rows.length) valid
  refine ⟨Nat.eq_of_beq_eq_true stamp, Nat.eq_of_beq_eq_true size,
    checked.2.1, ?_⟩
  intro x hx _
  exact (b.observed_output x).symm.trans (checked.2.2 x hx trivial)

end Entalith.Observation
