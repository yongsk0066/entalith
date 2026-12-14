import encoding.Octets

namespace Entalith.Octets

def Bytes (xs : List Nat) : Prop := xs.all (· < 256) = true

/-- A packed prefix followed by an arbitrary nonempty encoded suffix. -/
def prepend : List Nat → Nat → Nat
  | [], tail => tail
  | b :: bs, tail => b + prepend bs tail * 256

theorem prepend_append (xs ys : List Nat) (r : Nat) :
    prepend (xs ++ ys) r = prepend xs (prepend ys r) := by
  induction xs with
  | nil => rfl
  | cons b xs ih => rw [List.cons_append, prepend, prepend, ih]

theorem prepend_pos (xs : List Nat) {r : Nat} (h : 0 < r) :
    0 < prepend xs r := by
  induction xs with
  | nil => exact h
  | cons b xs ih => rw [prepend]; omega

theorem packed (xs : List Nat) : prepend xs 1 = pack xs := by
  induction xs with
  | nil => rfl
  | cons b xs ih => rw [prepend, pack_cons, ih]

theorem drop_succ (n bytes : Nat) : drop bytes (n+1) = drop (bytes / 256) n := by
  rw [drop, Nat.mul_succ, Nat.add_comm, Nat.shiftRight_add,
    Nat.shiftRight_eq_div_pow _ 8]
  rfl

theorem drop_prepend {xs : List Nat} (ok : Bytes xs) (r : Nat) :
    drop (prepend xs r) xs.length = r := by
  induction xs with
  | nil => simp [prepend, drop]
  | cons b xs ih =>
    obtain ⟨hb, hxs⟩ := Bool.and_eq_true_iff.mp ok
    rw [List.length_cons, drop_succ, prepend, Nat.add_mul_div_right _ _ (by decide),
      Nat.div_eq_of_lt (of_decide_eq_true hb), Nat.zero_add, ih hxs]

theorem split_prefix (src n : Nat) (nz : 0 < drop src n) :
    ∃ xs, Bytes xs ∧ xs.length = n ∧ src = prepend xs (drop src n) := by
  induction n generalizing src with
  | zero => exact ⟨[], rfl, rfl, by simp [drop, prepend]⟩
  | succ n ih =>
    rw [drop_succ] at nz ⊢
    obtain ⟨xs, hb, len, h⟩ := ih _ nz
    refine ⟨src % 256 :: xs, Bool.and_eq_true_iff.mpr
      ⟨decide_eq_true (Nat.mod_lt _ (by decide : 0 < 256)), hb⟩, by rw [List.length_cons, len], ?_⟩
    rw [prepend, ← h, Nat.mul_comm]
    exact (Nat.mod_add_div src 256).symm

private theorem value (xs : List Nat) (r : Nat) :
    prepend xs r = prepend xs 0 + r * 256^xs.length := by
  induction xs with
  | nil => simp [prepend]
  | cons b xs ih =>
    rw [prepend, prepend, ih, Nat.add_mul, List.length_cons, Nat.pow_succ, ← Nat.mul_assoc,
      Nat.add_assoc]

private theorem value_lt {xs : List Nat} (h : Bytes xs) :
    prepend xs 0 < 256^xs.length := by
  induction xs with
  | nil => exact Nat.zero_lt_one
  | cons b xs ih =>
    obtain ⟨hb, hxs⟩ := Bool.and_eq_true_iff.mp h
    have : b < 256 := of_decide_eq_true hb
    have := ih hxs
    rw [prepend, List.length_cons, Nat.pow_succ]
    omega

/-- Repack a length-delimited byte string without traversing the data in
    the kernel. The caller first checks that the suffix is nonzero. -/
def takePacked (src n : Nat) : Nat :=
  let limit := 1 <<< (8 * n)
  src % limit + limit

theorem take_prepend {xs : List Nat} (ok : Bytes xs) (r : Nat) :
    takePacked (prepend xs r) xs.length = pack xs := by
  have bound : 1 <<< (8 * xs.length) = 256 ^ xs.length := by
    rw [Nat.shiftLeft_eq, Nat.one_mul, Nat.pow_mul]
  simp only [takePacked, bound]
  rw [value, Nat.add_mul_mod_self_right, Nat.mod_eq_of_lt (value_lt ok),
    ← packed, value xs 1, Nat.one_mul]

theorem octet_prepend {b r : Nat} (bound : b < 256) (nz : 0 < r) :
    octet (b + r * 256) = some (b, r) := by
  rw [octet, ite_eq_left (show 256 ≤ b + r * 256 by omega),
    Nat.add_mul_mod_self_right, Nat.mod_eq_of_lt bound, Nat.shiftRight_eq_div_pow]
  change some (b, (b + r * 256) / 256) = _
  rw [Nat.add_mul_div_right _ _ (by decide), Nat.div_eq_of_lt bound, Nat.zero_add]

end Entalith.Octets
