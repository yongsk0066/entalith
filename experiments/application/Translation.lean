import experiments.application.Reading

/- A measured table has one row for each input. Relate a single-branch
   question to all its rows, including rows that do not pass the filter. -/
namespace Application
open Entalith Binary Observation Projection

theorem fits_iff {epoch : Nat} {x : Sample} :
    fits epoch x = true ↔ permitted epoch [x.branch] x := by
  refine ⟨valid, fun h => ?_⟩
  have feasible := h.2.2
  unfold System.feasible at feasible
  simp only [fits, h.2.1, feasible, same_self]
  exact Bool.and_eq_true_iff.mpr ⟨Nat.beq_refl _, rfl⟩

private theorem enumerate {n : Nat} (x : Vec n) : ∃ i, i < 2^n ∧ bits n i = x := by
  let v := BitVec.ofBoolListLE (List.ofFn x)
  refine ⟨v.toNat, ?_, ?_⟩
  · simpa only [List.length_ofFn] using v.isLt
  · funext j
    change v.getLsbD j.val = x j
    rw [BitVec.getLsbD_ofBoolListLE, List.getD_eq_getElem?_getD, List.getElem?_ofFn]
    simp only [j.isLt, dite_eq_left, Option.getD_some]

/-- Translation does not presume that the visible answers agree, or even
    that some input passes. Both requirements are preserved in both directions. -/
structure Translation (epoch width : Nat) (b : Branch) (accept : Nat → Prop)
    (output : Nat → Vec width) : Prop where
  domain : ∀ i, accept i ↔ i < 2^b.source.inputs ∧ permitted epoch [b] (sample b i)
  reading : ∀ i, accept i → display width (sample b i) = output i

theorem Translation.equivalent {epoch width : Nat} {b : Branch} {accept : Nat → Prop}
    {output : Nat → Vec width} (t : Translation epoch width b accept output) (answer : Nat) :
    Contract epoch width answer [b] ↔ Unique accept output (bits width answer) := by
  have cover (x : Sample) (h : permitted epoch [b] x) : ∃ i, accept i ∧ sample b i = x := by
    rcases x with ⟨branch, input⟩
    have eq : branch = b := List.mem_singleton.mp h.1
    subst branch
    obtain ⟨i, bound, hi⟩ := enumerate input
    have sameInput : sample b i = ⟨b, input⟩ := congrArg (Sample.mk b) hi
    exact ⟨i, (t.domain i).mpr ⟨bound, sameInput.symm ▸ h⟩, sameInput⟩
  constructor
  · rintro ⟨⟨x, hx⟩, fixed⟩
    obtain ⟨i, hi, _⟩ := cover x hx
    refine ⟨⟨i, hi⟩, fun j hj _ => ?_⟩
    exact (t.reading j hj).symm.trans (fixed _ ((t.domain j).mp hj).2 trivial)
  · rintro ⟨⟨i, hi⟩, fixed⟩
    refine ⟨⟨_, ((t.domain i).mp hi).2⟩, fun x hx _ => ?_⟩
    obtain ⟨j, hj, rfl⟩ := cover x hx
    exact (t.reading j hj).trans (fixed j hj trivial)

end Application
