import library.codebook.Contract

/- How small can a fixed archive be, if the reader knows the writer?
   Only the seven token bytes are available. A position is copied as is. -/
namespace Application.Archive
open Entalith.Codebook

def token (t : Table) (i : Nat) : Nat := record t i / 256
def bank (i : Nat) : Nat := i &&& 224

def positions : List Nat :=
  [16, 17, 18, 21, 22, 25, 26, 27, 32, 33, 34, 35, 36, 40, 41, 42, 44]

def mask : List Nat → Nat
  | [] => 0
  | i :: rest => 2 ^ i ||| mask rest

def Separates (t : Table) (m : Nat) : Prop :=
  ∀ i, i < 256 → ∀ j, j < 256 →
    token t i &&& m = token t j &&& m → bank i = bank j

def question (t : Table) (m i : Nat) : Query :=
  ⟨m, token t i &&& m, 224, some (bank i)⟩

/-- A candidate decoder is just a packed string of three-bit entries.
    A collision in this index is harmless only if the answers agree. -/
def offset (value : Nat) : Nat := 3 * (value % 1207)

def decode (entries value : Nat) : Nat :=
  32 * ((entries >>> offset value) % 8)

def accepts (t : Table) (entries : Nat) : Bool :=
  consistent t && eachByte fun i =>
    decode entries (token t i &&& mask positions) == bank i

def Works (t : Table) : Prop :=
  Separates t (mask positions) ∧ ∀ i, i < 256 → Contract t (question t (mask positions) i)

theorem allReaders {t : Table} {entries : Nat} (ok : accepts t entries = true) : Works t := by
  have ⟨provider, rows⟩ := Bool.and_eq_true_iff.mp ok
  have unique : Separates t (mask positions) := by
    intro i hi j hj eq
    have read (x : Nat) (hx : x < 256) :
        decode entries (token t x &&& mask positions) = bank x :=
      Nat.eq_of_beq_eq_true (eachByte_sound rows x hx)
    rw [← read i hi, ← read j hj, eq]
  refine ⟨unique, fun i hi => ⟨certify t provider, ?_⟩⟩
  show Recovers t (question t (mask positions) i) (bank i)
  exact ⟨⟨i, hi, rfl⟩, fun j hj => unique j hj.1 i hi hj.2⟩

/- Any reader must separate each of these pairs of inputs to one writer.
   Count the first fifteen twice. Count the final triangle once. -/
structure Pair where
  reversed : Bool
  i : Nat
  j : Nat

def demands : List Pair :=
  let disjoint : List Pair := [
    ⟨true, 2, 130⟩, ⟨true, 2, 66⟩, ⟨true, 2, 34⟩,
    ⟨false, 64, 96⟩, ⟨false, 32, 96⟩,
    ⟨false, 176, 192⟩, ⟨false, 160, 192⟩, ⟨false, 160, 224⟩, ⟨false, 1, 129⟩,
    ⟨true, 1, 129⟩, ⟨true, 1, 65⟩, ⟨true, 1, 33⟩,
    ⟨false, 16, 160⟩, ⟨true, 33, 177⟩, ⟨false, 9, 92⟩]
  disjoint ++ disjoint ++ [⟨true, 144, 176⟩, ⟨true, 0, 176⟩, ⟨true, 0, 144⟩]

def difference (a b : Table) (p : Pair) : Nat :=
  let t := if p.reversed then b else a
  token t p.i ^^^ token t p.j

def score : List Nat → Nat → Nat
  | [], _ => 0
  | d :: ds, m => score ds m + if d &&& m ≠ 0 then 1 else 0

private theorem zero_score (ds : List Nat) : score ds 0 = 0 := by
  induction ds with
  | nil => rfl
  | cons d ds ih => simp [score, ih]

private theorem full_score (ds : List Nat) (m : Nat) (hits : ∀ d ∈ ds, d &&& m ≠ 0) :
    score ds m = ds.length := by
  induction ds with
  | nil => rfl
  | cons d ds ih =>
    rw [score, ite_eq_left (hits d List.mem_cons_self)]
    exact congrArg Nat.succ (ih fun x hx => hits x (List.mem_cons_of_mem _ hx))

private theorem union_le (ds : List Nat) (x y : Nat) :
    score ds (x ||| y) ≤ score ds x + score ds y := by
  induction ds with
  | nil => exact Nat.le_refl _
  | cons d ds ih =>
    simp only [score, Nat.and_or_distrib_left]
    rw [Nat.add_add_add_comm]
    apply Nat.add_le_add ih
    by_cases hx : d &&& x = 0
    · simp [hx]
    · rw [ite_eq_left hx]
      exact Nat.le_add_right_of_le (by split <;> decide)

private theorem capacity (ds : List Nat) (ps : List Nat)
    (within : ∀ k ∈ ps, k < 56) (atMost : ∀ k, k < 56 → score ds (2 ^ k) ≤ 2) :
    score ds (mask ps) ≤ 2 * ps.length := by
  induction ps with
  | nil =>
    rw [mask, zero_score]
    exact Nat.le_refl _
  | cons k ks ih =>
    rw [mask, List.length_cons, Nat.mul_succ, Nat.add_comm]
    exact Nat.le_trans (union_le ds _ _) (Nat.add_le_add
      (atMost k (within k List.mem_cons_self))
      (ih (fun i hi => within i (List.mem_cons_of_mem _ hi))))

/-- Any two working readers must hit every weighted pair. Each copied
    position can hit at most two, so 33 hits require at least 17 bits. -/
theorem minimum (a b : Table)
    (limit : (List.range 56).all
      (fun k => decide (score (demands.map (difference a b)) (2 ^ k) ≤ 2)) = true)
    (ps : List Nat) (within : ∀ k ∈ ps, k < 56)
    (ha : Separates a (mask ps)) (hb : Separates b (mask ps)) : 17 ≤ ps.length := by
  have different : ∀ p ∈ demands, p.i < 256 ∧ p.j < 256 ∧ bank p.i ≠ bank p.j := by
    have valid : demands.all
        (fun p => decide (p.i < 256 ∧ p.j < 256 ∧ bank p.i ≠ bank p.j)) = true := by decide
    simpa only [List.all_eq_true, decide_eq_true_eq] using valid
  let ds := demands.map (difference a b)
  have full : score ds (mask ps) = 33 := by
    change score ds (mask ps) = ds.length
    apply full_score
    intro d hd
    obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hd
    obtain ⟨hi, hj, ne⟩ := different p hp
    have sep : Separates (if p.reversed then b else a) (mask ps) := by split <;> assumption
    intro bad
    rw [difference, Nat.and_xor_distrib_right] at bad
    apply ne
    apply sep p.i hi p.j hj
    exact (Nat.xor_zero _).symm.trans (by rw [← bad, ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor])
  have upper := capacity ds ps within (fun k hk =>
    of_decide_eq_true (List.all_eq_true.mp limit k (List.mem_range.mpr hk)))
  rw [full] at upper
  exact (Nat.lt_or_ge 16 ps.length).elim (fun h => h) fun h =>
    False.elim (Nat.not_succ_le_self 32 (Nat.le_trans upper (Nat.mul_le_mul_left 2 h)))

def Decodes (t : Table) (read : Nat → Nat) : Prop :=
  ∀ i, i < 256 → read (token t i) = bank i

structure Design (a b c : Table) : Prop where
  layout : positions.length = 17 ∧ (∀ k ∈ positions, k < 56) ∧ mask positions = 0x171f0e670000
  original : Works a
  reversed : Works b
  optimal : ∀ ps, (∀ k ∈ ps, k < 56) → Separates a (mask ps) → Separates b (mask ps) →
    17 ≤ ps.length
  folded : ∀ read, ¬Decodes c read
  unknown : ∀ read, Decodes a read → ¬Decodes b read

def check (a b c : Table) (first second : Nat) : Bool :=
  accepts a first && accepts b second &&
    (List.range 56).all (fun k => decide (score (demands.map (difference a b)) (2 ^ k) ≤ 2)) &&
    token c 66 == token c 98 && token a 1 == token b 128

theorem design (a b c : Table) (first second : Nat) (ok : check a b c first second = true) :
    Design a b c := by
  simp only [check, Bool.and_eq_true] at ok
  obtain ⟨⟨⟨⟨left, right⟩, limit⟩, collision⟩, hidden⟩ := ok
  refine ⟨⟨rfl, ?_, rfl⟩, allReaders left, allReaders right, minimum a b limit, ?_, ?_⟩
  · have valid : positions.all (fun k => decide (k < 56)) = true := by decide
    simpa only [List.all_eq_true, decide_eq_true_eq] using valid
  · intro read hc
    have bad := (hc 66 (by decide)).symm.trans
      ((congrArg read (Nat.eq_of_beq_eq_true collision)).trans (hc 98 (by decide)))
    exact (by decide : bank 66 ≠ bank 98) bad
  · intro read ha hb
    have bad := (ha 1 (by decide)).symm.trans
      ((congrArg read (Nat.eq_of_beq_eq_true hidden)).trans (hb 128 (by decide)))
    exact (by decide : bank 1 ≠ bank 128) bad

end Application.Archive
