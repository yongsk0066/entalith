import library.binary.Observation

/- One bit per input assignment. This is a way to check truth tables from
   ordinary affine questions. The specification remains pointwise. -/
namespace Application.Planes
open Entalith Binary Observation

variable {n m : Nat}

abbrev Columns (n : Nat) := Fin n → Nat

def atRow (x : Columns n) (i : Nat) : Vec n := fun j => (x j).testBit i

def ones (count : Nat) := 2^count - 1

/- Only the in-range bits are needed. Prove this special case directly
   so the strict replay does not import a classical subtraction lemma. -/
private theorem one_bit {i n : Nat} (h : i < n) : (ones n).testBit i = true := by
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero i h)
  | succ n ih =>
    have pos := Nat.two_pow_pos n
    have eq : ones (n+1) = 2^n + ones n := by
      unfold ones
      rw [Nat.pow_succ, Nat.mul_two, Nat.add_sub_assoc pos]
    rw [eq]
    rcases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ h) with rfl | lt
    · have bound : ones i < 2^i := Nat.sub_lt pos (by decide)
      rw [Nat.testBit_two_pow_add_eq, Nat.testBit_lt_two_pow bound]
      rfl
    · rw [Nat.testBit_two_pow_add_gt lt, ih lt]

/-- Enumerating one more input bit duplicates each earlier column.
    The new column is zero on the first half and one on the second. -/
def column (j : Nat) : Nat → Nat
  | 0 => 0
  | n+1 =>
    let size := 2^(2^n)
    let low := column j n % size
    size * (if j = n then ones (2^n) else low) + low

theorem column_bit (j n i : Nat) (h : i < 2^n) :
    (column j n).testBit i = i.testBit j := by
  induction n generalizing i with
  | zero =>
    have hz : i = 0 := Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ h)
    subst i
    simp [column]
  | succ n ih =>
    rw [column, Nat.testBit_two_pow_mul_add _ (Nat.mod_lt _ (Nat.two_pow_pos _))]
    have low (k : Nat) (hk : k < 2^n) :
        (column j n % 2^(2^n)).testBit k = k.testBit j := by
      simp only [Nat.testBit_mod_two_pow, hk, decide_true, Bool.true_and, ih k hk]
    by_cases half : i < 2^n
    · rw [ite_eq_left half, low _ half]
    rw [ite_eq_right half]
    have hi := Nat.le_of_not_lt half
    have hk : i - 2^n < 2^n := by
      rw [Nat.pow_succ, Nat.mul_two] at h
      exact Nat.lt_of_add_lt_add_left ((Nat.add_sub_of_le hi).symm ▸ h)
    by_cases top : j = n
    · subst j
      rw [ite_eq_left rfl, one_bit hk]
      conv => rhs; rw [← Nat.add_sub_of_le hi, Nat.testBit_two_pow_add_eq, Nat.testBit_lt_two_pow hk]
      rfl
    rw [ite_eq_right top, low _ hk]
    rcases Nat.lt_or_gt_of_ne top with before | after
    · exact (Nat.testBit_two_pow_add_gt before (i-2^n)).symm.trans
        (congrArg (fun x => Nat.testBit x j) (Nat.add_sub_of_le hi))
    have lim : i < 2^j := Nat.lt_of_lt_of_le h (Nat.pow_le_pow_right (by decide) after)
    rw [Nat.testBit_lt_two_pow lim, Nat.testBit_lt_two_pow (Nat.lt_of_le_of_lt (Nat.sub_le i _) lim)]

def inputs (n : Nat) : Columns n := fun j => column j.val n

theorem input_row {i : Nat} (h : i < 2^n) : atRow (inputs n) i = bits n i :=
  funext fun j => column_bit j.val n i h

private def linear (a : Vec n) (x : Columns n) : List (Fin n) → Nat
  | [] => 0
  | j :: rest => (if a j then x j else 0) ^^^ linear a x rest

private theorem linear_bit (a : Vec n) (x : Columns n) (ids : List (Fin n)) (i : Nat) :
    (linear a x ids).testBit i = parity (fun j => a j && atRow x i j) ids := by
  induction ids with
  | nil => simp [linear, parity]
  | cons j rest ih =>
    rw [linear, Nat.testBit_xor, ih, parity]
    cases a j <;> simp [atRow]

def multiply (a : Matrix m n) (x : Columns n) : Columns m :=
  fun j => linear (a j) x (List.finRange n)

theorem multiply_row (a : Matrix m n) (x : Columns n) (i : Nat) :
    atRow (multiply a x) i = mul a (atRow x i) :=
  funext fun j => linear_bit (a j) x _ i

def transform (count : Nat) (p : Map) (x : Columns n) : Columns p.rows.length :=
  fun j => multiply (matrix _ p.rows) x j ^^^
    (if p.offset.testBit j.val then ones count else 0)

theorem transform_row {i count : Nat} (h : i < count) (p : Map) (x : Columns n) :
    atRow (transform count p x) i = p.run (atRow x i) := by
  unfold Map.run
  rw [← multiply_row]
  funext j
  cases off : p.offset.testBit j.val <;> simp [atRow, transform, plus, bits, off, one_bit h]

private def filter (count : Nat) (x : Columns n) (wanted : Vec n) : List (Fin n) → Nat
  | [] => ones count
  | j :: rest =>
    (if wanted j then x j else x j ^^^ ones count) &&& filter count x wanted rest

def select (count : Nat) (x : Columns n) (wanted : Vec n) : Nat :=
  filter count x wanted (List.finRange n)

theorem selected {i count : Nat} (h : i < count) (x : Columns n) (wanted : Vec n) :
    (select count x wanted).testBit i = true ↔ atRow x i = wanted := by
  have atIds (ids : List (Fin n)) : (filter count x wanted ids).testBit i = true ↔
      ∀ j, j ∈ ids → atRow x i j = wanted j := by
    induction ids with
    | nil => simp [filter, one_bit h]
    | cons j rest ih =>
      rw [filter, Nat.testBit_and, Bool.and_eq_true, ih, List.forall_mem_cons]
      cases wanted j <;> simp [atRow, one_bit h]
  exact (atIds _).trans ⟨fun f => funext fun j => f j (List.mem_finRange j),
    fun eq j _ => congrFun eq j⟩

end Application.Planes
