import experiments.maintenance.Range

/- Print bit 0 first. The constant occupies bit n, including at width 32.
   This independent experiment does not change the observation decoder. -/
namespace Entalith.Binary.Packed
open Change

variable {m n k : Nat}

private def digit (b : Bool) : Nat := if b then 1 else 0

def row : {n : Nat} → Vec n → Bool → Nat
  | 0, _, b => digit b
  | _+1, a, b => (row (fun j => a j.succ) b <<< 1) ||| digit (a 0)

def read (n : Nat) (w : Nat) : Vec n := fun i => w.testBit i

private theorem low (b : Bool) : (digit b).testBit 0 = b := by
  cases b <;> rfl

private theorem high (b : Bool) (i : Nat) : (digit b).testBit (i+1) = false := by
  rw [Nat.testBit_succ]
  cases b <;> exact Nat.zero_testBit _

private theorem head (a : Vec (n+1)) (b : Bool) : (row a b).testBit 0 = a 0 := by
  rw [row, Nat.testBit_or, Nat.testBit_shiftLeft, low]
  rfl

private theorem tail (a : Vec (n+1)) (b : Bool) (i : Nat) :
    (row a b).testBit (i+1) = (row (fun j : Fin n => a j.succ) b).testBit i := by
  rw [row, Nat.testBit_or, Nat.testBit_shiftLeft, high, Bool.or_false]
  simp

theorem coordinates (a : Vec n) (b : Bool) : read n (row a b) = a := by
  induction n with
  | zero => exact funext fun i => Fin.elim0 i
  | succ n ih =>
    funext i
    cases i using Fin.cases with
    | zero => exact head a b
    | succ j => exact (tail a b j).trans (congrFun (ih fun i => a i.succ) j)

theorem constant (a : Vec n) (b : Bool) : (row a b).testBit n = b := by
  induction n with
  | zero => exact low b
  | succ n ih => exact (tail a b n).trans (ih _)

theorem above (a : Vec n) (b : Bool) (i : Nat) (h : n < i) : (row a b).testBit i = false := by
  induction n generalizing i with
  | zero =>
    cases i with
    | zero => exact False.elim (Nat.lt_irrefl _ h)
    | succ i => exact high b i
  | succ n ih =>
    cases i with
    | zero => exact False.elim (Nat.not_lt_zero _ h)
    | succ i => exact (tail a b i).trans (ih _ i (Nat.lt_of_succ_lt_succ h))

theorem bounded (a : Vec n) (b : Bool) : row a b < 2^(n+1) := by
  have eq : row a b % 2^(n+1) = row a b := by
    apply Nat.eq_of_testBit_eq
    intro i
    rw [Nat.testBit_mod_two_pow]
    by_cases h : i < n+1
    · rw [decide_eq_true h, Bool.true_and]
    · rw [above a b i (Nat.le_of_not_lt h), Bool.and_false]
  exact eq ▸ Nat.mod_lt _ (Nat.two_pow_pos _)

theorem roundtrip (w : Nat) (h : w < 2^(n+1)) : row (read n w) (w.testBit n) = w := by
  apply Nat.eq_of_testBit_eq
  intro i
  rcases Nat.lt_trichotomy i n with lt | eq | gt
  · exact congrFun (coordinates (read n w) (w.testBit n)) ⟨i, lt⟩
  · subst i
    exact constant _ _
  · rw [above _ _ i gt, Nat.testBit_lt_two_pow (Nat.lt_of_lt_of_le h (Nat.pow_le_pow_right (by decide) gt))]

def decode (n w : Nat) : Option (Vec n × Bool) :=
  if 1 ≤ n ∧ n ≤ 32 ∧ w < 2^(n+1) then some (read n w, w.testBit n) else none

theorem canonical (w : Nat) (a : Vec n) (b : Bool) :
    decode n w = some (a, b) ↔ 1 ≤ n ∧ n ≤ 32 ∧ row a b = w := by
  constructor
  · intro h
    unfold decode at h
    split at h
    · next ok =>
        cases h
        exact ⟨ok.1, ok.2.1, roundtrip _ ok.2.2⟩
    · cases h
  · rintro ⟨l, r, rfl⟩
    rw [decode, ite_eq_left ⟨l, r, bounded a b⟩, coordinates, constant]

def selectRows (u : Vec m) (rows : Fin m → Nat) : List (Fin m) → Nat
  | [] => 0
  | j :: rest => (if u j then rows j else 0) ^^^ selectRows u rows rest

private theorem atBit (u : Vec m) (rows : Fin m → Nat) (ids : List (Fin m)) (i : Nat) :
    (selectRows u rows ids).testBit i = parity (fun j => u j && (rows j).testBit i) ids := by
  induction ids with
  | nil => exact Nat.zero_testBit _
  | cons j ids ih =>
    rw [selectRows, Nat.testBit_xor, parity, ih]
    cases u j <;> simp

def packedMix (u : Vec m) (a : Matrix m n) (b : Vec m) : Nat :=
  selectRows u (fun i => row (a i) (b i)) (List.finRange m)

theorem combined (u : Vec m) (a : Matrix m n) (b : Vec m) :
    packedMix u a b = row (combine u a) (dot u b) := by
  apply Nat.eq_of_testBit_eq
  intro i
  rw [packedMix, atBit]
  rcases Nat.lt_trichotomy i n with lt | eq | gt
  · have get (r : Vec n) (v : Bool) : (row r v).testBit i = r ⟨i, lt⟩ :=
      congrFun (coordinates r v) ⟨i, lt⟩
    simp only [get]
    rfl
  · subst i
    simp only [constant]
    rfl
  · simp only [above _ _ i gt, Bool.and_false]
    induction List.finRange m with
    | nil => rfl
    | cons j ids ih => rw [parity, ih, Bool.false_xor]

def parityWord : Nat → Nat → Bool
  | 0, _ => false
  | n+1, x => x.testBit 0 ^^ parityWord n (x >>> 1)

private theorem skip (f : Vec (n+1)) (ids : List (Fin n)) :
    parity f (ids.map Fin.succ) = parity (fun i => f i.succ) ids := by
  induction ids with
  | nil => rfl
  | cons i ids ih => rw [List.map_cons, parity, parity, ih]

theorem parityBits (n w : Nat) :
    parityWord n w = parity (read n w) (List.finRange n) := by
  induction n generalizing w with
  | zero => rfl
  | succ n ih =>
    rw [parityWord, ih, List.finRange_succ, parity, skip]
    have shift : read n (w >>> 1) = fun i : Fin n => read (n+1) w i.succ := by
      funext i
      simp only [read, Nat.testBit_shiftRight, Fin.val_succ, Nat.add_comm 1]
    rw [shift]
    rfl

theorem product (a x : Vec n) (b : Bool) :
    parityWord n (row a b &&& row x false) = dot a x := by
  rw [parityBits, dot]
  congr 1
  funext i
  rw [read, Nat.testBit_and]
  exact congr (congrArg Bool.and (congrFun (coordinates a b) i)) (congrFun (coordinates x false) i)

theorem injective (a x : Vec n) (b y : Bool) :
    row a b = row x y ↔ a = x ∧ b = y := by
  constructor
  · intro h
    exact ⟨(coordinates a b).symm.trans ((congrArg (read n) h).trans (coordinates x y)),
           (constant a b).symm.trans ((congrArg (fun w : Nat => w.testBit n) h).trans (constant x y))⟩
  · rintro ⟨rfl, rfl⟩
    rfl

def packedWitness (a : Matrix m n) (b : Vec m) (x : Vec n) : Bool :=
  let word := row x false
  Finite.all fun i => parityWord n (row (a i) (b i) &&& word) == b i

theorem witness (a : Matrix m n) (b : Vec m) (x : Vec n) :
    packedWitness a b x = same (mul a x) b := by
  simp only [packedWitness, product, same, mul]

def packedCheck (s : System m n k) (p : Vec k) (w : Factor m n k) : Bool :=
  let rows := fun i => row (s.a i) (s.b i)
  matchesIndex s.index w.index &&
  packedWitness s.a s.b w.witness &&
  Finite.all (fun i => selectRows (w.mix i) rows (List.finRange m) ==
    row (s.f i) (p i ^^ s.offset i))

private theorem natEq {a b : Nat} : (a == b) = true ↔ a = b :=
  ⟨Nat.eq_of_beq_eq_true, fun h => h ▸ Nat.beq_refl _⟩

private theorem xor_iff (a b c : Bool) : a = (b ^^ c) ↔ (a ^^ c) = b := by
  cases a <;> cases b <;> cases c <;> decide

theorem factor (s : System m n k) (p : Vec k) (w : Factor m n k) :
    packedCheck s p w = checkFactor s p w := by
  apply Bool.eq_iff_iff.mpr
  simp only [packedCheck, checkFactor, witness, Bool.and_eq_true_iff]
  have one (i : Fin k) : (packedMix (w.mix i) s.a s.b == row (s.f i) (p i ^^ s.offset i)) = true ↔
      s.f i = compose w.mix s.a i ∧ plus (mul w.mix s.b) s.offset i = p i := by
    rw [combined, natEq, injective, xor_iff, eq_comm (a := combine _ _)]
    rfl
  constructor
  · rintro ⟨ab, ok⟩
    have each := fun i => (one i).mp (Finite.of_all ok i)
    exact ⟨⟨ab, allTrue fun i => equalVec (each i).1⟩, equalVec (funext fun i => (each i).2)⟩
  · rintro ⟨⟨ab, ok⟩, answer⟩
    exact ⟨ab, allTrue fun i => (one i).mpr ⟨equal (Finite.of_all ok i), congrFun (equal answer) i⟩⟩

def packedDirection (s : System m n k) (w : Direction n) : Bool :=
  matchesIndex s.index w.index &&
  packedWitness s.a s.b w.witness &&
  packedWitness s.a zero w.delta &&
  !packedWitness s.f zero w.delta

theorem direction (s : System m n k) (w : Direction n) :
    packedDirection s w = checkDirection s w := by
  simp only [packedDirection, witness, checkDirection]

def packedContradiction (s : System m n k) (w : Contradiction m n) : Bool :=
  matchesIndex s.index w.index && (packedMix w.rows s.a s.b == row (zero : Vec n) true)

theorem contradiction (s : System m n k) (w : Contradiction m n) :
    packedContradiction s w = checkContradiction s w := by
  apply Bool.eq_iff_iff.mpr
  simp only [packedContradiction, checkContradiction, combined, Bool.and_eq_true_iff,
             natEq, injective, and_assoc]
  exact and_congr_right fun _ => and_congr_left fun _ => ⟨equalVec, equal⟩

/-- The first printed bit is at position n-1 in a base-two integer.
    Reverse exactly n coefficients, keeping the constant separate. -/
def fromPrinted (n word : Nat) : Vec n := fun i => word.testBit (n - (i.val + 1))

theorem printed (a : Vec n) : fromPrinted n (row (fun i => a i.rev) false) = a := by
  funext i
  rw [fromPrinted, ← Fin.val_rev]
  exact (congrFun (coordinates (fun j : Fin n => a j.rev) false) i.rev).trans
    (congrArg a (Fin.rev_rev i))

theorem sound (s : System m n k) (p : Vec k) (w : Factor m n k)
    (ok : packedCheck s p w = true) :
    s.index = w.index ∧ Projection.Unique s.feasible s.output p := by
  rw [factor] at ok
  exact factor_sound s p w ok

end Entalith.Binary.Packed
