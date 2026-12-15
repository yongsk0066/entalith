import library.Quantitative

namespace Entalith.Sampling
open Quantitative

/-- x and y are whole codes. u and v are ideal readings in quarter codes. -/
structure Taps where
  x : Nat
  y : Nat
  u : Nat
  v : Nat
  deriving BEq

def inRange (p : Nat × Nat) := p.1 ≤ 1020 ∧ p.2 ≤ 1020

def close (p q : Nat × Nat) (e : Nat) := Within p.1 q.1 e ∧ Within p.2 q.2 e

def Calibrated (p : Taps) : Prop :=
  p.x ≤ 255 ∧ p.y ≤ 255 ∧ inRange (p.u, p.v) ∧ close (p.u, p.v) (4*p.x, 4*p.y) 1

def valid (p : Taps) : Bool :=
  decide (p.x ≤ 255 ∧ p.y ≤ 255 ∧ p.u ≤ 1020 ∧ p.v ≤ 1020 ∧
    p.u ≤ 4*p.x + 1 ∧ 4*p.x ≤ p.u + 1 ∧ p.v ≤ 4*p.y + 1 ∧ 4*p.y ≤ p.v + 1)

theorem valid_iff (p : Taps) : valid p = true ↔ Calibrated p := by
  simp [valid, Calibrated, inRange, close, Within, Between, and_assoc]

/-- The exact mean of two quarter codes, expressed in eighths. -/
def mean (p : Nat × Nat) := p.1 + p.2

theorem stable : LipschitzOn inRange close mean 2 := by
  intro a b e _ _ h
  unfold close Within Between at h
  unfold Within Between mean
  constructor <;> omega

/-- Round half ties up to a whole code. The ABI reports half codes. -/
def rounded (p : Taps) := 2 * ((p.x + p.y + 1) / 2)

theorem rounding (p : Taps) : Between (mean (4*p.x, 4*p.y)) (4 * rounded p) 0 4 := by
  simp only [Between, mean, rounded]
  constructor <;> omega

/-- One quarter per tap, followed by at most one half from rounding.
    Both intermediate pairs are inside the calibrated square. -/
theorem directed (p : Taps) (h : Calibrated p) : Between (p.u + p.v) (4 * rounded p) 2 6 := by
  have bounded : inRange (4*p.x, 4*p.y) := by
    obtain ⟨hx, hy, _⟩ := h
    simp only [inRange]
    constructor <;> omega
  exact compose stable h.2.2.1 bounded h.2.2.2 (rounding p)

inductive Screen where
  | symmetric
  | directed
  deriving BEq

def Screen.down : Screen → Nat
  | .symmetric => 6
  | .directed => 2

theorem bound (s : Screen) (p : Taps) (h : Calibrated p) :
    Between (p.u + p.v) (4 * rounded p) s.down 6 := by
  have actual := directed p h
  have lower : 2 ≤ s.down := by cases s <;> decide
  exact ⟨Nat.le_trans actual.1 (Nat.add_le_add_left lower _), actual.2⟩

structure Band where
  lo : Nat
  hi : Nat
  deriving BEq

def Band.contains (b : Band) (v : Nat) : Bool := decide (b.lo ≤ v ∧ v ≤ b.hi)

/-- The ABI reports twice a whole code. In eighths, a possible
    measurement must therefore be a multiple of eight. This screen
    uses only the ideal readings, never the actual rounded return. -/
def possible (s : Screen) (b : Band) (p : Taps) : Bool :=
  gridOverlap 8 (4*b.lo) (4*b.hi) (p.u + p.v) s.down 6

theorem possible_iff {s : Screen} {b : Band} {p : Taps} :
    possible s b p = true ↔
    ∃ k, b.contains (2*k) = true ∧ Between (p.u + p.v) (k*8) s.down 6 := by
  rw [possible, gridOverlap_iff (by decide)]
  apply exists_congr
  intro k
  rw [Band.contains, decide_eq_true_iff]
  constructor
  · rintro ⟨⟨lo, hi⟩, err⟩
    exact ⟨⟨by omega, by omega⟩, err⟩
  · rintro ⟨⟨lo, hi⟩, err⟩
    exact ⟨⟨by omega, by omega⟩, err⟩

/-- Observations that allow exactly the same return codes also
    retain exactly the same candidates for a fixed screen. -/
theorem possible_congr {a b : Band}
    (same : ∀ k, a.contains (2*k) = true ↔ b.contains (2*k) = true)
    (s : Screen) (p : Taps) :
    possible s a p = true ↔ possible s b p = true := by
  rw [possible_iff, possible_iff]
  exact exists_congr (fun k => and_congr_left' (same k))

theorem covers (s : Screen) (b : Band) (p : Taps) (h : Calibrated p)
    (ok : b.contains (rounded p) = true) : possible s b p = true := by
  apply possible_iff.mpr
  refine ⟨(p.x + p.y + 1) / 2, ok, ?_⟩
  rw [show (p.x + p.y + 1) / 2 * 8 = 4 * rounded p by unfold rounded; omega]
  exact bound s p h

end Entalith.Sampling
