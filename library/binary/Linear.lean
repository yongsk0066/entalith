import library.Finite

namespace Entalith.Binary

abbrev Vec (n : Nat) := Fin n → Bool
abbrev Matrix (rows columns : Nat) := Fin rows → Vec columns

variable {n m k : Nat}

def zero : Vec n := fun _ => false
def plus (x y : Vec n) : Vec n := fun i => x i ^^ y i

def same (x y : Vec n) := Finite.all (fun i => x i == y i)

theorem equal {x y : Vec n} (ok : same x y = true) : x = y := by
  funext i
  have h : (x i == y i) = true := Finite.of_all ok i
  cases a : x i <;> cases b : y i <;> simp [a, b] at h <;> rfl

theorem same_self (x : Vec n) : same x x = true := by
  unfold same Finite.all
  suffices ∀ l, l ≤ n →
      Finite.below (fun i => if h : i < n then x ⟨i, h⟩ == x ⟨i, h⟩ else false) l = true
    from this n (Nat.le_refl _)
  intro l
  induction l with
  | zero => exact fun _ => rfl
  | succ l ih =>
    intro h
    rw [Finite.below, dite_eq_left (Nat.lt_of_succ_le h), ih (Nat.le_of_succ_le h)]
    cases x ⟨l, Nat.lt_of_succ_le h⟩ <;> rfl

theorem plus_zero (x : Vec n) : plus x zero = x :=
  funext fun i => Bool.xor_false (x i)

theorem plus_cancel {x y c : Vec n} (h : plus x c = plus y c) : x = y :=
  funext fun i => Bool.xor_left_inj.mp (congrFun h i)

theorem zero_of_plus {x h : Vec n} (eq : x = plus x h) : h = zero := by
  funext i
  exact Bool.xor_right_inj.mp ((congrFun eq.symm i).trans (Bool.xor_false (x i)).symm)

def parity (f : Vec n) : List (Fin n) → Bool
  | [] => false
  | i :: rest => f i ^^ parity f rest

theorem parity_xor (f g : Vec n) (ids : List (Fin n)) :
    parity (plus f g) ids = (parity f ids ^^ parity g ids) := by
  induction ids with
  | nil => rfl
  | cons i ids ih =>
    simp only [parity, ih]
    exact (show ∀ a b c d : Bool, ((a ^^ b) ^^ (c ^^ d)) = ((a ^^ c) ^^ (b ^^ d))
      by decide) (f i) (g i) _ _

def dot (x y : Vec n) : Bool :=
  parity (fun j => x j && y j) (List.finRange n)

def mul (a : Matrix m n) (x : Vec n) : Vec m := fun i => dot (a i) x

def combine (u : Vec m) (a : Matrix m n) : Vec n :=
  fun j => dot u (fun i => a i j)

def compose (mix : Matrix k m) (a : Matrix m n) : Matrix k n :=
  fun i => combine (mix i) a

theorem dot_zero (x : Vec n) : dot zero x = false := by
  unfold dot
  induction List.finRange n with
  | nil => rfl
  | cons i ids ih => rw [parity, ih]; rfl

theorem dot_plus (a b x : Vec n) : dot (plus a b) x = (dot a x ^^ dot b x) := by
  unfold dot
  rw [← parity_xor]
  simp only [plus, Bool.and_xor_distrib_right]
  rfl

theorem mul_plus (a : Matrix m n) (x y : Vec n) :
    mul a (plus x y) = plus (mul a x) (mul a y) := by
  funext i
  change dot (a i) (plus x y) = (dot (a i) x ^^ dot (a i) y)
  unfold dot
  rw [← parity_xor]
  simp only [plus, Bool.and_xor_distrib_left]
  rfl

/-- Evaluating a row combination commutes with multiplication by a column. -/
theorem dot_combine (u : Vec m) (a : Matrix m n) (x : Vec n) :
    dot (combine u a) x = dot u (mul a x) := by
  suffices ∀ ids, dot (fun j => parity (fun i => u i && a i j) ids) x =
      parity (fun i => u i && dot (a i) x) ids from this (List.finRange m)
  intro ids
  induction ids with
  | nil => exact dot_zero x
  | cons i ids ih =>
    simp only [parity]
    cases u i with
    | false => simpa only [Bool.false_and, Bool.false_xor] using ih
    | true =>
      simp only [Bool.true_and, ← ih]
      exact dot_plus (a i) (fun j => parity (fun r => u r && a r j) ids) x

theorem mul_compose (mix : Matrix k m) (a : Matrix m n) (x : Vec n) :
    mul (compose mix a) x = mul mix (mul a x) :=
  funext fun i => dot_combine (mix i) a x

end Entalith.Binary
