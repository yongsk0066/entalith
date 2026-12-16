import library.binary.Certificates
import library.Change

namespace Entalith.Binary.Change
open Projection

variable {m n k p q : Nat}

private theorem parity_perm (f : Vec m) {xs ys : List (Fin m)} (h : xs.Perm ys) :
    parity f xs = parity f ys := by
  induction h with
  | nil => rfl
  | cons _ _ ih => rw [parity, parity, ih]
  | swap x y rest =>
    simp only [parity]
    exact (show ∀ a b c : Bool, (a ^^ (b ^^ c)) = (b ^^ (a ^^ c)) by decide) _ _ _
  | trans _ _ ih jh => exact ih.trans jh

private theorem mapped (f : Vec m) (π : Fin m → Fin m) (ids : List (Fin m)) :
    parity f (ids.map π) = parity (fun i => f (π i)) ids := by
  induction ids with
  | nil => rfl
  | cons i ids ih => rw [List.map_cons, parity, ih, parity]

/-- A permutation of occurrences, including duplicates. Apply the same
    permutation to the coefficients and to each column, including the RHS. -/
theorem reorder (π : Fin m → Fin m)
    (permutation : ((List.finRange m).map π).Perm (List.finRange m)) (u x : Vec m) :
    dot (fun i => u (π i)) (fun i => x (π i)) = dot u x :=
  (mapped (fun i => u i && x i) π (List.finRange m)).symm.trans (parity_perm _ permutation)

theorem reorderRows (π : Fin m → Fin m)
    (permutation : ((List.finRange m).map π).Perm (List.finRange m))
    (mix : Matrix k m) (a : Matrix m n) (b : Vec m) :
    let next := fun i j => mix i (π j)
    compose next (fun i => a (π i)) = compose mix a ∧
    mul next (fun i => b (π i)) = mul mix b :=
  ⟨funext fun i => funext fun j => reorder π permutation (mix i) (fun l => a l j),
   funext fun i => reorder π permutation (mix i) b⟩

/-- Even a partial correspondence of equations can suffice for an existing
    factor. Check the combinations it uses, the reading and a current witness.
    This theorem makes no equality claim about the two feasible sets. -/
theorem carryFactor (old : System m n k) (next : System p n k) (answer : Vec k)
    (w : Factor m n k) (mix : Matrix k p) (x : Vec n)
    (valid : checkFactor old answer w = true)
    (columns : next.index = old.index) (witness : next.feasible x)
    (linear : compose mix next.a = compose w.mix old.a)
    (rhs : mul mix next.b = mul w.mix old.b)
    (reading : next.f = old.f) (shift : next.offset = old.offset) :
    checkFactor next answer ⟨w.index, x, mix⟩ = true := by
  obtain ⟨ab, ans⟩ := Bool.and_eq_true_iff.mp valid
  obtain ⟨a, rows⟩ := Bool.and_eq_true_iff.mp ab
  obtain ⟨idx, _⟩ := Bool.and_eq_true_iff.mp a
  have eq : mul next.a x = next.b := witness
  unfold checkFactor
  simp only [columns, idx, eq, same_self, reading, shift, linear, rhs, rows, ans, Bool.and_self]

private def sameRows (a b : Matrix m n) : Bool := Finite.all (fun i => same (a i) (b i))

private theorem rowsEq {a b : Matrix m n} (h : sameRows a b = true) : a = b :=
  funext fun i => equal (Finite.of_all h i)

/-- Map current inputs back through x ↦ D x + z. Each old equation after substitution
    is a linear combination C of the current equations, including its RHS.
    The public reading must commute with D, including its offset. -/
def checkMap (old : System m n k) (next : System p q k)
    (d : Matrix n q) (c : Matrix m p) (z : Vec n) (x : Vec q) : Bool :=
  same (mul next.a x) next.b &&
  sameRows (compose old.a d) (compose c next.a) &&
  same (plus (mul c next.b) (mul old.a z)) old.b &&
  sameRows (compose old.f d) next.f &&
  same (plus (mul old.f z) old.offset) next.offset

theorem reuse (old : System m n k) (next : System p q k)
    (d : Matrix n q) (c : Matrix m p) (z : Vec n) (x : Vec q) (answer : Vec k)
    (h : Unique old.feasible old.output answer)
    (ok : checkMap old next d c z x = true) :
    Unique next.feasible next.output answer := by
  obtain ⟨abc, shift⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨ab, reading⟩ := Bool.and_eq_true_iff.mp abc
  obtain ⟨a, rhs⟩ := Bool.and_eq_true_iff.mp ab
  obtain ⟨live, rows⟩ := Bool.and_eq_true_iff.mp a
  refine Projection.Change.recode (r := fun i j => j = plus (mul d i) z) h
    ⟨x, equal live⟩ ?_ id rfl ?_
  · intro i hi
    refine ⟨plus (mul d i) z, ?_, rfl⟩
    change mul next.a i = next.b at hi
    rw [System.feasible, mul_plus, ← mul_compose, rowsEq rows, mul_compose, hi, equal rhs]
  · intro i j _ _ related
    subst j
    change next.output i = old.output (plus (mul d i) z)
    rw [System.output, System.output, mul_plus, ← mul_compose, rowsEq reading, ← equal shift]
    funext l
    exact (Bool.xor_assoc _ _ _).symm

end Entalith.Binary.Change
