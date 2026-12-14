import library.Finite

namespace Entalith.Polynomial

/-- Coefficient i of a binary polynomial is bit i. For byte operands and a monic
    degree-eight modulus, cancelling the outgoing term takes at most one XOR. -/
def timesX (modulus a : Nat) : Nat :=
  (a <<< 1) ^^^ (if a.testBit 7 then modulus else 0)

/-- XOR the selected powers a, X a, ..., reducing each shift modulo the polynomial. -/
def terms (modulus a b : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 =>
    (if b.testBit 0 then a else 0) ^^^ terms modulus (timesX modulus a) (b >>> 1) n

def product (modulus a b : Nat) : Nat := terms modulus a b 8

theorem timesX_zero (p : Nat) : timesX p 0 = 0 := by
  simp [timesX]

theorem timesX_xor (p a b : Nat) : timesX p (a ^^^ b) = timesX p a ^^^ timesX p b := by
  have swap (u v w x : Nat) : (u ^^^ v) ^^^ (w ^^^ x) = (u ^^^ w) ^^^ (v ^^^ x) := by
    rw [Nat.xor_assoc, ← Nat.xor_assoc v, Nat.xor_comm v w, Nat.xor_assoc,
        ← Nat.xor_assoc u]
  unfold timesX
  rw [Nat.shiftLeft_xor_distrib, Nat.testBit_xor, swap (a <<< 1) _ (b <<< 1)]
  cases a.testBit 7 <;> cases b.testBit 7 <;> simp [Nat.xor_self]

theorem terms_shift (p a b n : Nat) :
    terms p (timesX p a) b n = timesX p (terms p a b n) := by
  induction n generalizing a b with
  | zero => exact (timesX_zero p).symm
  | succ n ih =>
    simp only [terms, timesX_xor, ih]
    cases b.testBit 0 <;> simp [timesX_zero]

theorem zero_left (p b : Nat) : product p 0 b = 0 := by
  suffices ∀ n b, terms p 0 b n = 0 from this 8 b
  intro n
  induction n with
  | zero => exact fun _ => rfl
  | succ n ih => intro b; simp [terms, timesX_zero, ih]

theorem zero_right (p a : Nat) : product p a 0 = 0 := by
  suffices ∀ n a, terms p a 0 n = 0 from this 8 a
  intro n
  induction n with
  | zero => exact fun _ => rfl
  | succ n ih => intro a; simp [terms, ih]

set_option maxRecDepth 2048 in
theorem one_left (b : Fin 256) : product 0x11D 1 b.val = b.val := by
  have check : Finite.below (fun i => product 0x11D 1 i == i) 256 = true := by decide +kernel
  exact Nat.eq_of_beq_eq_true (Finite.of_below check _ b.isLt)

/-- Carryless multiplication without reduction, in Horner order. -/
def raw (a b : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => (if b.testBit 0 then a else 0) ^^^ (raw a (b >>> 1) n <<< 1)

/-- Polynomial long division, eliminating degrees 7+n down through 8. -/
def cancel (p x i : Nat) : Nat := x ^^^ (if x.testBit (8 + i) then p <<< i else 0)

def divide (p x : Nat) : Nat → Nat
  | 0 => x
  | n + 1 => divide p (cancel p x n) n

def remainder (p a b : Nat) : Nat := divide p (raw a b 8) 7

theorem cancel_xor (p x y i : Nat) :
    cancel p (x ^^^ y) i = cancel p x i ^^^ cancel p y i := by
  unfold cancel
  rw [Nat.testBit_xor]
  cases x.testBit (8 + i) <;> cases y.testBit (8 + i) <;>
    simp [Nat.xor_assoc, Nat.xor_comm (p <<< i) y, Nat.xor_self,
      Nat.xor_comm (p <<< i) (y ^^^ (p <<< i))]

theorem divide_xor (p x y n : Nat) :
    divide p (x ^^^ y) n = divide p x n ^^^ divide p y n := by
  induction n generalizing x y with
  | zero => rfl
  | succ n ih => simp only [divide, cancel_xor, ih]

theorem divide_byte (p a n : Nat) (h : a < 2^8) : divide p a n = a := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have bound : a < 2^(8+n) := Nat.lt_of_lt_of_le h
      (Nat.pow_le_pow_right (by decide) (Nat.le_add_right 8 n))
    simp [divide, cancel, Nat.testBit_lt_two_pow bound, ih]

theorem divide_shift (p x n : Nat) :
    divide p (x <<< 1) (n+1) = timesX p (divide p x n) := by
  induction n generalizing x with
  | zero => simp [divide, cancel, Nat.testBit_shiftLeft, timesX] <;> rfl
  | succ n ih =>
    have step : cancel p (x <<< 1) (n+1) = cancel p x n <<< 1 := by
      rw [cancel, Nat.testBit_shiftLeft, ← Nat.add_assoc, Nat.add_sub_cancel,
          Nat.shiftLeft_add p n 1, cancel, Nat.shiftLeft_xor_distrib]
      have pos : 8 + n + 1 ≥ 1 := Nat.le_add_left 1 _
      cases x.testBit (8 + n) <;> simp [pos]
    rw [divide, step, ih, divide]

/-- The bit-serial algorithm and the independent long-division specification agree. -/
theorem product_correct (p a b : Nat) (ha : a < 256) :
    product p a b = remainder p a b := by
  suffices ∀ n b, terms p a b (n+1) = divide p (raw a b (n+1)) n from this 7 b
  intro n
  induction n with
  | zero => intro b; simp [raw, terms, divide]
  | succ n ih =>
    intro b
    rw [raw, divide_xor, divide_shift, ← ih, terms, terms_shift]
    rw [divide_byte]
    cases b.testBit 0 <;> simp [ha]

end Entalith.Polynomial
