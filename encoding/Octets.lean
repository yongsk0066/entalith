namespace Entalith.Octets

/-- The low eight bits hold the first byte. A final 01 marker outside the
    payload preserves length, including any trailing zeros. -/
def pack (bs : List Nat) : Nat :=
  bs.reverse.foldl (fun n b => b + (n <<< 8)) 1

def encode (bs : List Nat) : Option Nat :=
  if bs.all (· < 256) then some (pack bs) else none

def octet (input : Nat) : Option (Nat × Nat) :=
  if input ≥ 256 then some (input % 256, input >>> 8) else none

def drop (bytes n : Nat) : Nat := bytes >>> (8 * n)

def atOffset (bytes n : Nat) : Fin 256 :=
  ⟨drop bytes n % 256, Nat.mod_lt _ (by decide)⟩

def sized (bytes n : Nat) : Bool := drop bytes n == 1

/-- Consume only the indicated octets. The tail keeps its length marker. -/
def strip (bytes : Nat) : List Nat → Option Nat
  | [] => some bytes
  | b :: bs => do
    let (first, tail) ← octet bytes
    if first == b then strip tail bs else none

theorem pack_cons (b : Nat) (bs : List Nat) :
    pack (b :: bs) = b + pack bs * 256 := by
  unfold pack
  rw [List.reverse_cons, List.foldl_append]
  exact congrArg (b + ·) (Nat.shiftLeft_eq _ 8)

private theorem full (b : Nat) (bs : List Nat) : 256 ≤ pack (b :: bs) := by
  rw [pack_cons]
  have positive : 1 ≤ pack bs := by
    induction bs with
    | nil => exact Nat.le_refl 1
    | cons a rest ih =>
      rw [pack_cons]
      exact Nat.le_trans (by decide : 1 ≤ 256)
        (Nat.le_trans (Nat.mul_le_mul_right 256 ih) (Nat.le_add_left _ _))
  exact Nat.le_trans (Nat.mul_le_mul_right 256 positive) (Nat.le_add_left _ _)

theorem octet_cons {b : Nat} (hb : b < 256) (bs : List Nat) :
    octet (pack (b :: bs)) = some (b, pack bs) := by
  rw [octet, ite_eq_left (full b bs), pack_cons, Nat.add_mul_mod_self_right,
      Nat.mod_eq_of_lt hb, Nat.shiftRight_eq_div_pow]
  change some (b, (b + pack bs * 256) / 256) = _
  rw [Nat.add_mul_div_right _ _ (by decide), Nat.div_eq_of_lt hb, Nat.zero_add]

private theorem unique {xs ys : List Nat} (hx : xs.all (· < 256) = true)
    (hy : ys.all (· < 256) = true) (eq : pack xs = pack ys) : xs = ys := by
  induction xs generalizing ys with
  | nil =>
    cases ys with
    | nil => rfl
    | cons b bs => exact False.elim ((by decide : ¬ 256 ≤ pack []) (eq.symm ▸ full b bs))
  | cons a as ih =>
    cases ys with
    | nil => exact False.elim ((by decide : ¬ 256 ≤ pack []) (eq ▸ full a as))
    | cons b bs =>
      obtain ⟨ha, has⟩ := Bool.and_eq_true_iff.mp hx
      obtain ⟨hb, hbs⟩ := Bool.and_eq_true_iff.mp hy
      have parts := congrArg octet eq
      rw [octet_cons (of_decide_eq_true ha), octet_cons (of_decide_eq_true hb)] at parts
      obtain ⟨rfl, tail⟩ := Prod.mk.inj (Option.some.inj parts)
      rw [ih has hbs tail]

/-- A successful comparison cannot confuse different lengths or payloads. -/
theorem encode_injective {xs ys : List Nat} {n : Nat}
    (x : encode xs = some n) (y : encode ys = some n) : xs = ys := by
  unfold encode at x y
  split at x <;> try contradiction
  split at y <;> try contradiction
  exact unique (by assumption) (by assumption) (Option.some.inj (x.trans y.symm))

/-- Sequential and indexed reads consume the same prefix. -/
theorem readPrefix (xs ys : List Nat) (ok : xs.all (· < 256) = true) :
    strip (pack (xs ++ ys)) xs = some (pack ys) ∧
    drop (pack (xs ++ ys)) xs.length = pack ys := by
  induction xs with
  | nil => exact ⟨rfl, by rw [List.nil_append, List.length_nil, drop, Nat.mul_zero, Nat.shiftRight_zero]⟩
  | cons a as ih =>
    obtain ⟨ha, has⟩ := Bool.and_eq_true_iff.mp ok
    have h : a < 256 := of_decide_eq_true ha
    have tail := ih has
    rw [List.cons_append]
    constructor
    · rw [strip, octet_cons h]
      change (if a == a then strip (pack (as ++ ys)) as else none) = _
      rw [ite_eq_left (show (a == a) = true from Nat.beq_refl a)]
      exact tail.1
    · rw [List.length_cons, drop, Nat.mul_succ, Nat.add_comm, Nat.shiftRight_add,
          pack_cons, Nat.shiftRight_eq_div_pow _ 8]
      change ((a + pack (as ++ ys) * 256) / 256) >>> (8 * as.length) = _
      rw [Nat.add_mul_div_right _ _ (by decide), Nat.div_eq_of_lt h, Nat.zero_add]
      exact tail.2

theorem readAfter (xs ys : List Nat) (ok : xs.all (· < 256) = true)
    (b : Nat) (hb : b < 256) :
    (atOffset (pack (xs ++ b :: ys)) xs.length).val = b := by
  change drop (pack (xs ++ b :: ys)) xs.length % 256 = b
  rw [(readPrefix xs (b :: ys) ok).2, pack_cons]
  exact (Nat.add_mul_mod_self_right _ _ _).trans (Nat.mod_eq_of_lt hb)

theorem sized_encode {xs : List Nat} {n : Nat} (ok : encode xs = some n) :
    sized n xs.length = true := by
  unfold encode at ok
  split at ok <;> try contradiction
  have h := (readPrefix xs [] (by assumption)).2
  rw [List.append_nil, Option.some.inj ok] at h
  rw [sized, h]
  rfl

private theorem shorter {bytes i j : Nat} (lt : i < j) (nz : drop bytes i ≠ 0) :
    drop bytes j < drop bytes i := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_lt lt
  rw [Nat.add_assoc, drop, Nat.mul_add, Nat.shiftRight_add]
  change drop bytes i >>> (8 * (k+1)) < drop bytes i
  rw [Nat.shiftRight_eq_div_pow]
  exact Nat.div_lt_self (Nat.pos_of_ne_zero nz)
    (Nat.one_lt_pow (Nat.ne_of_gt (Nat.mul_pos (by decide) (Nat.succ_pos k))) (by decide))

/-- Matching nonempty encoded tails determine the byte count uniquely.
    Empty payloads still have a nonzero marker. -/
theorem sameOffset {bytes i j : Nat} (same : drop bytes i = drop bytes j)
    (nz : drop bytes i ≠ 0) : i = j := by
  rcases Nat.lt_trichotomy i j with lt | eq | gt
  · exact False.elim ((Nat.ne_of_lt (shorter lt nz)) same.symm)
  · exact eq
  · exact False.elim ((Nat.ne_of_lt (shorter gt (same ▸ nz))) same)

end Entalith.Octets
