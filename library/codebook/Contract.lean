/- The independent goal supplies a total observation for every input octet,
   a byte map and a fixed-width codebook. No program is executed here. -/
namespace Entalith.Codebook

/-- Sixteen rows per chunk in input order. The first octet is least significant. -/
structure Table where
  epoch : Nat
  width : Nat
  mapping : List Nat
  codes : List Nat
  records : List Nat

structure Query where
  mask : Nat
  retained : Nat
  project : Nat
  answer : Option Nat

def cell (words : List Nat) (width index : Nat) : Nat :=
  (words[index / 16]?.getD 0 >>> (8 * width * (index % 16))) % (256 ^ width)

def key (t : Table) (i : Nat) : Nat := cell t.mapping 1 i

def encoding (t : Table) (i : Nat) : Nat := cell t.codes t.width (key t i)

def record (t : Table) (i : Nat) : Nat := cell t.records (t.width + 1) i

/-- The first returned octet is the mapped byte. Every remaining octet
    agrees with the independent code for that byte, including padding. -/
def Conforms (t : Table) : Prop :=
  ∀ i, i < 256 → record t i = key t i + 256 * encoding t i

def Fits (t : Table) (q : Query) (i : Nat) : Prop :=
  i < 256 ∧ (record t i / 256 &&& q.mask) = q.retained

def Recovers (t : Table) (q : Query) (answer : Nat) : Prop :=
  (∃ i, Fits t q i) ∧ ∀ i, Fits t q i → (i &&& q.project) = answer

def Conflict (t : Table) (q : Query) : Prop :=
  ∃ i j, Fits t q i ∧ Fits t q j ∧ (i &&& q.project) ≠ (j &&& q.project)

theorem noAnswer {t : Table} {q : Query} (conflict : Conflict t q) (value : Nat) :
    ¬Recovers t q value := by
  obtain ⟨i, j, hi, hj, diff⟩ := conflict
  exact fun h => diff ((h.2 i hi).trans (h.2 j hj).symm)

def Contract (t : Table) (q : Query) : Prop :=
  Conforms t ∧ match q.answer with
    | some value => Recovers t q value
    | none => Conflict t q ∧ ∀ value, ¬Recovers t q value

/-- Each row fact covers all masks, including queries chosen by later modules. -/
theorem transfer {t : Table} (ok : Conforms t) (q : Query) (i : Nat) :
    Fits t q i ↔ i < 256 ∧ (encoding t i &&& q.mask) = q.retained := by
  have row (hi : i < 256) : record t i / 256 = encoding t i := by
    rw [ok i hi, Nat.add_mul_div_left _ _ (by decide : 0 < 256)]
    have bound : key t i < 256 := Nat.mod_lt _ (by decide : 0 < 256 ^ 1)
    rw [Nat.div_eq_of_lt bound, Nat.zero_add]
  exact and_congr_right fun hi => by rw [row hi]

def every (p : Nat → Bool) : Nat → Bool
  | 0 => true
  | n + 1 => p n && every p n

private theorem atIndex {p : Nat → Bool} {n : Nat} (h : every p n = true)
    (i : Nat) (hi : i < n) : p i = true := by
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero _ hi)
  | succ n ih =>
    have both := Bool.and_eq_true_iff.mp h
    exact (Nat.eq_or_lt_of_le (Nat.le_of_lt_succ hi)).elim
      (fun e => e.symm ▸ both.1) (ih both.2)

/-- A shallow check over a fixed octet domain. -/
def eachByte (p : Nat → Bool) : Bool :=
  every (fun a => every (fun b => p (a * 16 + b)) 16) 16

theorem eachByte_sound {p : Nat → Bool} (h : eachByte p = true) (i : Nat)
    (hi : i < 256) : p i = true := by
  have low : i % 16 < 16 := Nat.mod_lt _ (by decide)
  have high : i / 16 < 16 := (Nat.div_lt_iff_lt_mul (by decide : 0 < 16)).mpr hi
  have result := atIndex (atIndex h _ high) _ low
  rw [Nat.mul_comm, Nat.div_add_mod] at result
  exact result

def consistent (t : Table) : Bool :=
  eachByte fun i => record t i == key t i + 256 * encoding t i

theorem certify (t : Table) (h : consistent t = true) : Conforms t := by
  intro i hi
  exact Nat.eq_of_beq_eq_true (eachByte_sound h i hi)

def hit (t : Table) (q : Query) (i : Nat) : Bool :=
  decide (i < 256) && decide ((encoding t i &&& q.mask) = q.retained)

def fixed (t : Table) (q : Query) (i : Nat) : Bool :=
  match q.answer with
  | none => false
  | some value => hit t q i &&
      eachByte (fun j => !hit t q j || decide ((j &&& q.project) = value))

def differs (t : Table) (q : Query) (i j : Nat) : Bool :=
  q.answer.isNone && hit t q i && hit t q j && decide ((i &&& q.project) ≠ (j &&& q.project))

theorem hit_iff {t : Table} (ok : Conforms t) (q : Query) (i : Nat) :
    hit t q i = true ↔ Fits t q i := by
  rw [transfer ok]
  simp only [hit, Bool.and_eq_true, decide_eq_true_eq]

theorem recover (t : Table) (q : Query) (i : Nat) (ok : Conforms t)
    (h : fixed t q i = true) : Contract t q := by
  refine ⟨ok, ?_⟩
  unfold fixed at h
  cases a : q.answer with
  | none => rw [a] at h; contradiction
  | some value =>
    rw [a] at h
    have both := Bool.and_eq_true_iff.mp h
    refine ⟨⟨i, (hit_iff ok q i).mp both.1⟩, ?_⟩
    intro j hj
    have equation := eachByte_sound both.2 j hj.1
    simp only [(hit_iff ok q j).mpr hj, Bool.not_true, Bool.false_or, decide_eq_true_eq] at equation
    exact equation

theorem refute (t : Table) (q : Query) (i j : Nat) (ok : Conforms t)
    (h : differs t q i j = true) : Contract t q := by
  refine ⟨ok, ?_⟩
  simp only [differs, Bool.and_eq_true, hit_iff ok, decide_eq_true_eq] at h
  cases a : q.answer with
  | some value => simp [a] at h
  | none =>
    have pair : Conflict t q := ⟨i, j, h.1.1.2, h.1.2, h.2⟩
    exact ⟨pair, noAnswer pair⟩

end Entalith.Codebook
