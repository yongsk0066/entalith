import library.sampling.Mean
import library.wasm.Linear
import library.wasm.Mask
import library.wasm.Module

namespace Entalith.Sampling
open Wasm Quantitative

structure Image where
  name : List Nat
  packed : Nat

def input (n : Nat) : Word := ⟨n % 2^32, Nat.mod_lt _ (by decide)⟩

/-- The caller asks about the return of the export in the selected memory.
    Neither the rounded specification nor the ideal reading defines this test. -/
def Observed (c : Code) (m : Memory) (b : Band) (p : Taps) : Prop :=
  ∃ n v next, Executes c m (input p.x) (input p.y) n (.returned v next) ∧
    b.lo ≤ v.val ∧ v.val ≤ b.hi

/-- A total, state-preserving specification for admitted calls, in half and
    eighth codes respectively. No assumption about the caller's memory. -/
def Implements (c : Code) : Prop :=
  ∀ m p, Calibrated p → ∃ n v,
    Executes c m (input p.x) (input p.y) n (.returned v m) ∧
    v.val = rounded p ∧ Between (p.u + p.v) (4 * v.val) 2 6

theorem observed_iff {c : Code} (impl : Implements c)
    (m : Memory) (b : Band) (p : Taps) (h : Calibrated p) :
    Observed c m b p ↔ b.contains (rounded p) = true := by
  obtain ⟨n,v,run,value,_⟩ := impl m p h
  rw [← value, Band.contains, decide_eq_true_iff]
  constructor
  · rintro ⟨_,_,_,other,inside⟩
    cases (run.unique other).2
    exact inside
  · exact fun inside => ⟨n, v, m, run, inside⟩

private theorem mask (n : Nat) (h : n < 512) : n &&& 510 = 2 * (n / 2) := by
  have low : (n &&& 510) % 2 ≠ 1 := fun eq =>
    (by decide : 510 % 2 ≠ 1) (Nat.and_mod_two_eq_one.mp eq).2
  have high : (n &&& 510) / 2 = n / 2 := by
    rw [Nat.and_div_two]
    exact (maskByte (n / 2)).trans (Nat.mod_eq_of_lt (by omega))
  omega

/-- For byte inputs x+y+1 fits in nine bits. Only the low nine bits
    of the constant mask can affect a calibrated result. -/
private def meanMask (u v : Form) : Bool :=
  decide (u.first = 1 ∧ u.second = 1 ∧ u.bias.val = 1 ∧
          v.first = 0 ∧ v.second = 0 ∧ v.bias.val % 512 = 510)

private theorem exactMean {u v : Form} {p : Taps} (spec : meanMask u v = true)
    (h : Calibrated p) :
    (band (u.eval (input p.x) (input p.y)) (v.eval (input p.x) (input p.y))).val = rounded p := by
  obtain ⟨ax,ay,bx,cx,cy,maskBits⟩ := of_decide_eq_true spec
  obtain ⟨hx,hy,_⟩ := h
  have small : p.x + p.y + 1 < 2^9 := by omega
  simp only [band, Form.eval, input, ax, ay, bx, cx, cy, Nat.zero_mul, Nat.one_mul, Nat.zero_add,
    Nat.mod_eq_of_lt v.bias.isLt, Nat.mod_eq_of_lt (show p.x < 2^32 by omega),
    Nat.mod_eq_of_lt (show p.y < 2^32 by omega),
    Nat.mod_eq_of_lt (show p.x + p.y + 1 < 2^32 by omega)]
  have low : (p.x + p.y + 1 &&& v.bias.val) < 2^9 := Nat.lt_of_le_of_lt Nat.and_le_left small
  rw [← Nat.mod_eq_of_lt low, Nat.and_mod_two_pow, Nat.mod_eq_of_lt small]
  change v.bias.val % 2^9 = 510 at maskBits
  rw [maskBits]
  exact mask _ small

def recognizes (c : Code) : Bool :=
  match Masked.analyze c with
  | some (u,v) => meanMask u v || meanMask v u
  | none => false

/-- This tests an expression recovered from the program, independently of
    operand order, grouping, redundant constants and high mask bits. -/
theorem implements {c : Code} (ok : recognizes c = true) : Implements c := by
  intro m p h
  unfold recognizes at ok
  split at ok <;> try contradiction
  rename_i u v eq
  have run := Masked.sound eq m (input p.x) (input p.y)
  refine ⟨_,_,run,?_⟩
  have value : (band (u.eval (input p.x) (input p.y)) (v.eval (input p.x) (input p.y))).val =
      rounded p := by
    cases Bool.or_eq_true_iff.mp ok with
    | inl forward => exact exactMean forward h
    | inr reverse =>
      change _ &&& _ = rounded p
      rw [Nat.and_comm]
      exact exactMean reverse h
  exact ⟨value,by rw [value]; exact directed p h⟩

def installed (i : Image) : Bool :=
  match decodeModule i.name i.packed with
  | none => false
  | some mod => recognizes mod.code && (instantiate mod).isSome

def Linked (i : Image) (mod : Module) (m : Memory) : Prop :=
  (∃ xs, Octets.encode xs = some i.packed ∧ Describes i.name xs mod) ∧
  instantiate mod = some m ∧ Implements mod.code

theorem link (i : Image) (ok : installed i = true) : ∃ mod m, Linked i mod m := by
  unfold installed at ok
  split at ok
  · contradiction
  · rename_i mod decoded
    obtain ⟨matchCode,init⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨m,started⟩ := Option.isSome_iff_exists.mp init
    exact ⟨mod, m, (decoded_iff _ _ _).mp decoded, started,implements matchCode⟩

end Entalith.Sampling
