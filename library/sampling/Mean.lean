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
  simp [valid, Calibrated, inRange, close, Within, and_assoc]

/-- The exact mean of two quarter codes, expressed in eighths. -/
def mean (p : Nat × Nat) := p.1 + p.2

theorem stable : LipschitzOn inRange close mean 2 := by
  intro a b e _ _ h
  unfold close Within at h
  unfold Within mean
  constructor <;> omega

/-- Round half ties up to a whole code. The ABI reports half codes. -/
def rounded (p : Taps) := 2 * ((p.x + p.y + 1) / 2)

theorem rounding (p : Taps) : Within (mean (4*p.x, 4*p.y)) (4 * rounded p) 4 := by
  simp only [Within, mean, rounded]
  constructor <;> omega

/-- One quarter per tap, followed by at most one half from rounding.
    Both intermediate pairs are inside the calibrated square. -/
theorem error (p : Taps) (h : Calibrated p) : Within (p.u + p.v) (4 * rounded p) 6 := by
  have bounded : inRange (4*p.x, 4*p.y) := by
    obtain ⟨hx, hy, _⟩ := h
    simp only [inRange]
    constructor <;> omega
  exact compose stable h.2.2.1 bounded h.2.2.2 (rounding p)

structure Band where
  lo : Nat
  hi : Nat
  deriving BEq

def Band.contains (b : Band) (v : Nat) : Bool := decide (b.lo ≤ v ∧ v ≤ b.hi)

/-- This cheap test never computes the rounded return. -/
def possible (b : Band) (p : Taps) : Bool :=
  decide (4*b.lo ≤ p.u + p.v + 6 ∧ p.u + p.v ≤ 4*b.hi + 6)

theorem covers (b : Band) (p : Taps) (h : Calibrated p)
    (ok : b.contains (rounded p) = true) : possible b p = true := by
  have inside := of_decide_eq_true ok
  exact decide_eq_true (overlap (error p h) ⟨Nat.mul_le_mul_left 4 inside.1,
    Nat.mul_le_mul_left 4 inside.2⟩)

end Entalith.Sampling
