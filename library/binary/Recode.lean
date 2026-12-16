import library.binary.Change
import library.binary.View

/- A change certificate for an observation with one interpretation.
   The checked mapping works on every allowed current input. -/
namespace Entalith.Observation.Recode
open Binary Projection

/-- Expose exactly the finite reading used by Contract. The check below
    also requires both declared widths to match the selected width. -/
def system (b : Branch) (width : Nat) :
    System b.source.equations.length b.source.inputs width :=
  let s := b.observed
  ⟨s.index, s.distinct, s.a, s.b,
   fun i => if h : i.val < b.view.rows.length then s.f ⟨i.val, h⟩ else zero,
   fun i => if h : i.val < b.view.rows.length then s.offset ⟨i.val, h⟩ else false⟩

theorem reading (b : Branch) (width : Nat) (x : Vec b.source.inputs) :
    (system b width).output x = (fun i : Fin width => read ⟨b, x⟩ i.val) := by
  funext i
  unfold read
  change (dot ((system b width).f i) x ^^ (system b width).offset i) =
    if h : i.val < b.view.rows.length then
      b.view.run (b.source.system.output x) ⟨i.val, h⟩ else false
  rw [← b.observed_output]
  by_cases h : i.val < b.view.rows.length
  · simp only [system, dite_eq_left h]
    rfl
  · simp only [system, dite_eq_right h, dot_zero]
    rfl

theorem single (epoch width answer : Nat) (b : Branch) (stamp : b.source.epoch = epoch) :
    Contract epoch width answer [b] ↔
    Unique (system b width).feasible (system b width).output (bits width answer) := by
  constructor
  · rintro ⟨⟨⟨a, x⟩, mem, _, valid⟩, sameValue⟩
    have eq : a = b := List.mem_singleton.mp mem
    subst a
    refine ⟨⟨x, valid⟩, fun y hy _ => ?_⟩
    exact (reading b width y).trans (sameValue ⟨b, y⟩ ⟨List.mem_cons_self, stamp, hy⟩ trivial)
  · rintro ⟨⟨x, valid⟩, sameValue⟩
    refine ⟨⟨⟨b, x⟩, List.mem_cons_self, stamp, valid⟩, ?_⟩
    rintro ⟨a, y⟩ ⟨mem, _, hy⟩ _
    have eq : a = b := List.mem_singleton.mp mem
    subst a
    exact (reading b width y).symm.trans (sameValue y hy trivial)

def rows (m n : Nat) (data : List Nat) : Matrix m n :=
  fun i => bits n (data[i.val]?.getD 0)

def check (before after width : Nat) (old next : Branch) (d c : List Nat) (shift word : Nat) : Bool :=
  (old.source.epoch == before && next.source.epoch == after) &&
  (old.view.rows.length == width && next.view.rows.length == width) &&
  (d.length == old.source.inputs && c.length == old.source.equations.length) &&
  Binary.Change.checkMap (system old width) (system next width)
    (rows _ _ d) (rows _ _ c) (bits _ shift) (bits _ word)

theorem apply (before after width answer : Nat) (old next : Branch)
    (d c : List Nat) (shift word : Nat)
    (h : Contract before width answer [old])
    (ok : check before after width old next d c shift word = true) :
    Contract after width answer [next] := by
  obtain ⟨shape, map⟩ := Bool.and_eq_true_iff.mp ok
  have stamps := (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp shape).1).1
  obtain ⟨prior, now⟩ := Bool.and_eq_true_iff.mp stamps
  exact (single after width answer next (Nat.eq_of_beq_eq_true now)).mpr
    (Binary.Change.reuse _ _ _ _ _ _ _ ((single before width answer old (Nat.eq_of_beq_eq_true prior)).mp h) map)

end Entalith.Observation.Recode
