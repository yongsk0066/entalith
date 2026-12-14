import review.Layout

namespace Layout

def pack (t : Tables) (address : Nat) : Byte :=
  if address < logBase then
    if h : address - expBase < 512 then t.exp ⟨address - expBase, h⟩ else 0
  else
    if h : address - logBase < 256 then t.log ⟨address - logBase, h⟩ else 0

theorem representable : Representable := by
  intro t
  refine ⟨pack t, ?_, ?_⟩
  · intro i
    unfold pack
    rw [ite_eq_left (show expBase + i.val < logBase from Nat.add_lt_add_left i.isLt expBase)]
    simp only [Nat.add_sub_cancel_left, dite_eq_left i.isLt]
  · intro i
    unfold pack
    rw [ite_eq_right (Nat.not_lt_of_le (Nat.le_add_right logBase i.val))]
    simp only [Nat.add_sub_cancel_left, dite_eq_left i.isLt]

theorem fits : Fits := by
  intro m a b
  have logFits (i : Byte) : logBase + i.val < endAddress :=
    Nat.lt_of_lt_of_le (Nat.add_lt_add_left i.isLt logBase) (by decide)
  have h : offset m a b < 512 :=
    Nat.add_lt_add (m (logBase + a.val)).isLt (m (logBase + b.val)).isLt
  exact ⟨logFits a, logFits b, h,
    Nat.lt_of_lt_of_le (Nat.add_lt_add_left h expBase) (by decide), by decide⟩

theorem preserves : Preserves := by
  intro t m intactAtCall a b
  unfold byArray byAddress offset
  rw [intactAtCall.2 a, intactAtCall.2 b, ← intactAtCall.1 (index (t.log a) (t.log b))]
  rfl

theorem agree (layout : Representable) (bounds : Fits) (contents : Preserves) : Agreement :=
  ⟨layout, bounds, contents⟩

-- Byte reads stay in bounds for *every* memory. Dropping table integrity
-- still breaks value preservation, even at the single input (1, 1).
theorem withoutIntegrity :
    ¬ (∀ t m, byArray t 1 1 = byAddress m 1 1) := by
  let t : Tables := ⟨fun _ => 1, fun _ => 0⟩
  let m : Memory := fun _ => 0
  exact fun h => (by decide : (1 : Byte) ≠ 0) (h t m)

end Layout
