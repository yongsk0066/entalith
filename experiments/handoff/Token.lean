import experiments.application.Consumer
import experiments.application.Literal

/- Use the returned seven-byte token as two i32 arguments. The first
   returned byte belongs to the constructor, not to this filter. -/
namespace Application.Token
open Entalith Wasm Codebook Consumer

def low (x : Nat) : Word := ⟨x % 2^32, Nat.mod_lt _ (by decide)⟩
def high (x : Nat) : Word := low (x >>> 32)

private theorem split (x y : Nat) (hx : x < 2^64) (hy : y < 2^64) :
    low x = low y ∧ high x = high y ↔ x = y := by
  constructor
  · rintro ⟨first, second⟩
    have lo : x % 2^32 = y % 2^32 := congrArg Fin.val first
    have hi : (x >>> 32) % 2^32 = (y >>> 32) % 2^32 := congrArg Fin.val second
    have small (v : Nat) (h : v < 2^64) : v / 2^32 < 2^32 :=
      (Nat.div_lt_iff_lt_mul (by decide : 0 < 2^32)).mpr h
    rw [Nat.shiftRight_eq_div_pow, Nat.shiftRight_eq_div_pow, Nat.mod_eq_of_lt (small x hx),
        Nat.mod_eq_of_lt (small y hy)] at hi
    exact (Nat.mod_add_div x (2^32)).symm.trans (by rw [lo, hi, Nat.mod_add_div])
  · rintro rfl
    exact ⟨rfl, rfl⟩

private theorem filterLow (x y : Nat) : band (low x) (low y) = low (x &&& y) :=
  Fin.ext Nat.and_mod_two_pow.symm

private theorem filterHigh (x y : Nat) : band (high x) (high y) = high (x &&& y) := by
  have both : ((x >>> 32) &&& (y >>> 32)) = (x &&& y) >>> 32 := by
    apply Nat.eq_of_testBit_eq
    intro i
    simp only [Nat.testBit_and, Nat.testBit_shiftRight]
  rw [high, high, high, filterLow, both]

def selected (t : Table) (q : Query) (m n : Memory) (i : Nat) : Prop :=
  let data := record t i / 256
  i < 256 ∧ Accept m n (low data) (low q.mask) (low q.retained) ∧
    Accept m n (high data) (high q.mask) (high q.retained)

def layout (t : Table) (q : Query) : Bool := t.width == 7 && decide (q.retained < 2^64)

theorem execute (t : Table) (q : Query) (m n : Memory) (valid : layout t q = true) :
    selected t q m n = Fits t q := by
  have ⟨length, value⟩ := Bool.and_eq_true_iff.mp valid
  have width := Nat.eq_of_beq_eq_true length
  funext i
  have size : record t i < 2^64 := by
    rw [record, width]
    exact Nat.mod_lt _ (by decide : 0 < 256^(7+1))
  have bound : record t i / 256 &&& q.mask < 2^64 :=
    Nat.lt_of_le_of_lt (Nat.le_trans Nat.and_le_left (Nat.div_le_self _ _)) size
  apply propext
  simp only [selected, Fits, accept_iff, filterLow, filterHigh]
  exact and_congr_right fun _ => split _ _ bound (of_decide_eq_true value)

/-- Every positive or conflicting claim is about caller inputs. The
    constructor value in slot zero need not identify the original input. -/
def Result (t : Table) (q : Query) : Prop :=
  Contract t q ∧ ∀ m n, match q.answer with
    | some y => (∃ i, selected t q m n i) ∧
        ∀ j, selected t q m n j → (j &&& q.project) = y
    | none => ∃ i j, selected t q m n i ∧ selected t q m n j ∧ (i &&& q.project) ≠ (j &&& q.project)

theorem deliver (t : Table) (q : Query) (evidence : Contract t q)
    (valid : layout t q = true) : Result t q := by
  refine ⟨evidence, ?_⟩
  intro m n
  have answer := evidence.2
  rw [execute t q m n valid]
  cases h : q.answer with
  | none => rw [h] at answer; exact answer.1
  | some y => rw [h] at answer; exact answer

def check (t : Table) (q : Query) (b : Observation.Branch) (width shift : Nat) :=
  layout t q && b.source.inputs == 8 &&
    ((width == 3 && shift == 5 && q.project == 224) ||
     (width == 8 && shift == 0 && q.project == 255)) &&
    eachByte (Literal.row width shift t q b)

structure Linked (t : Table) (q : Query) (b : Observation.Branch) (width shift : Nat) : Prop where
  outcome : Result t q
  executable : ∀ m n, Translation t.epoch width b (selected t q m n)
    (fun i => Observation.bits width ((i &&& q.project) >>> shift))
  guarantee : ∀ m n answer, Observation.Contract t.epoch width answer [b] ↔
    Projection.Unique (selected t q m n) (fun i => Observation.bits width ((i &&& q.project) >>> shift))
      (Observation.bits width answer)

theorem link (t : Table) (q : Query) (b : Observation.Branch) (width shift : Nat)
    (table : Contract t q) (ok : check t q b width shift = true) : Linked t q b width shift := by
  obtain ⟨head, rows⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨first, _⟩ := Bool.and_eq_true_iff.mp head
  obtain ⟨valid, size⟩ := Bool.and_eq_true_iff.mp first
  have trans := Literal.translate width shift t q b table (Nat.eq_of_beq_eq_true size) rows
  refine ⟨deliver t q table valid, ?_, ?_⟩
  · intro m n
    rw [execute t q m n valid]
    exact trans
  · intro m n
    rw [execute t q m n valid]
    exact trans.equivalent

end Application.Token
