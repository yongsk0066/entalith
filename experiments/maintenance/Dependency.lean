import library.binary.Change

/- A diagnostic for the loss of one reading bit. Compare the same input
   coordinates in both systems. This study is outside the verifier. -/
namespace Entalith.Binary.Change
open Core

variable {m n k p : Nat}

private theorem selected (a : Vec m) (is : List (Fin m))
    (h : parity a is = true) : ∃ i, a i = true := by
  induction is with
  | nil => cases h
  | cons i rest ih =>
    cases e : a i with
    | true => exact ⟨i, e⟩
    | false =>
      rw [parity, e, Bool.false_xor] at h
      exact ih h

/-- The change in a reading bit is the parity of the old equations selected
    for that bit whose left sides distinguish the two new inputs. No witness
    from the old domain need survive. The affine offsets cancel. -/
theorem differenceParity (old : System m n k) (next : System p n k)
    (answer : Vec k) (w : Factor m n k) (ok : checkFactor old answer w = true)
    (i : Fin k) (fixed : next.f i = old.f i) (x y : Vec n) :
    (next.output x i ^^ next.output y i) =
      dot (w.mix i) (plus (mul old.a x) (mul old.a y)) := by
  obtain ⟨prior, _⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨_, rows⟩ := Bool.and_eq_true_iff.mp prior
  have mix : old.f i = combine (w.mix i) old.a := equal (Finite.of_all rows i)
  change ((dot (next.f i) x ^^ next.offset i) ^^ (dot (next.f i) y ^^ next.offset i)) = _
  rw [fixed, mix, dot_combine, dot_combine]
  change _ = mul w.mix (plus (mul old.a x) (mul old.a y)) i
  rw [mul_plus]
  exact (show ∀ a b c : Bool, ((a ^^ c) ^^ (b ^^ c)) = (a ^^ b) by decide) _ _ _

/-- Every checked old combination explaining a lost bit uses some exact row
    occurrence that separates the conflict pair. That row cannot even be
    synthesized as a linear combination of the current equations. -/
theorem missingPremise (old : System m n k) (next : System p n k)
    (answer : Vec k) (w : Factor m n k) (ok : checkFactor old answer w = true)
    (i : Fin k) (fixed : next.f i = old.f i) (x y : Vec n)
    (hx : next.feasible x) (hy : next.feasible y)
    (lost : next.output x i ≠ next.output y i) :
    ∃ j, w.mix i j = true ∧ dot (old.a j) x ≠ dot (old.a j) y ∧
      ∀ u : Vec p, old.a j ≠ combine u next.a := by
  have flip : (next.output x i ^^ next.output y i) = true :=
    (show ∀ a b : Bool, a ≠ b → (a ^^ b) = true by decide) _ _ lost
  rw [differenceParity old next answer w ok i fixed x y] at flip
  unfold dot at flip
  obtain ⟨j, hj⟩ := selected _ _ flip
  obtain ⟨used, varies⟩ := Bool.and_eq_true_iff.mp hj
  have split : dot (old.a j) x ≠ dot (old.a j) y :=
    (show ∀ a b : Bool, (a ^^ b) = true → a ≠ b by decide) _ _ varies
  refine ⟨j, used, split, ?_⟩
  intro u eq
  apply split
  rw [eq, dot_combine, dot_combine, show mul next.a x = next.b from hx,
      show mul next.a y = next.b from hy]

end Entalith.Binary.Change
