import library.sampling.Mean
import library.wasm.Execution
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

def program : Code := ⟨[], [],
  [.get .l0, .get .l1, .add, .const 1, .add, .const 510, .band]⟩

private theorem mask (n : Nat) (h : n < 512) : n &&& 510 = 2 * (n / 2) := by
  have low : (n &&& 510) % 2 ≠ 1 := fun eq =>
    (by decide : 510 % 2 ≠ 1) (Nat.and_mod_two_eq_one.mp eq).2
  have high : (n &&& 510) / 2 = n / 2 := by
    rw [Nat.and_div_two]
    exact (maskByte (n / 2)).trans (Nat.mod_eq_of_lt (by omega))
  omega

private def result (p : Taps) : Word :=
  band (add (add (input p.x) (input p.y)) 1) 510

private theorem noWrap (p : Taps) (h : Calibrated p) : (result p).val = rounded p := by
  obtain ⟨hx,hy,_⟩ := h
  have small : p.x + p.y + 1 < 512 := by omega
  change (((p.x % 2^32 + p.y % 2^32) % 2^32 + 1) % 2^32 &&& 510) = _
  rw [Nat.mod_eq_of_lt (show p.x < 2^32 by omega),
      Nat.mod_eq_of_lt (show p.y < 2^32 by omega),
      Nat.mod_eq_of_lt (show p.x + p.y < 2^32 by omega),
      Nat.mod_eq_of_lt (show p.x + p.y + 1 < 2^32 by omega)]
  exact mask _ small

theorem implements : Implements program := by
  intro m p h
  have typing : WellTyped program := (checked_iff _).mp rfl
  have run : invoke program m 7 (input p.x) (input p.y) = .returned (result p) m := rfl
  obtain ⟨n,actual,_⟩ := (evaluation_iff typing (by intro e; contradiction)).mp run
  have value := noWrap p h
  exact ⟨n, result p, actual, value, by rw [value]; exact directed p h⟩

def recognizes : Code → Bool
  | ⟨[], [], [.get .l0, .get .l1, .add, .const a, .add, .const b, .band]⟩ =>
    decide (a = 1 ∧ b = 510)
  | _ => false

theorem recognized (c : Code) (h : recognizes c = true) : c = program := by
  unfold recognizes at h
  split at h
  · obtain ⟨rfl,rfl⟩ := of_decide_eq_true h
    rfl
  · contradiction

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
    exact ⟨mod, m, (decoded_iff _ _ _).mp decoded, started, by
      rw [recognized _ matchCode]
      exact implements⟩

end Entalith.Sampling
