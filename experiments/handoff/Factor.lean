import experiments.maintenance.Range

/- Reuse a calculation across a change in a binary observation. The current
   factor can be checked without a previous program or substitution. -/
namespace Entalith.Binary.Change

variable {m n k p q : Nat}

/-- Reconstruct just the residual. Both the row and its affine bit matter. -/
theorem patchRow (s : System m n k) (i : Fin k) (v : Bool) (known extra : Vec m)
    (linear : combine extra s.a = plus (s.f i) (combine known s.a))
    (rhs : dot extra s.b = (v ^^ s.offset i ^^ dot known s.b)) :
    combine (plus known extra) s.a = s.f i ∧
    (dot (plus known extra) s.b ^^ s.offset i) = v := by
  constructor
  · funext j
    change dot (plus known extra) (fun r => s.a r j) = _
    rw [dot_plus]
    change (combine known s.a j ^^ combine extra s.a j) = _
    rw [linear]
    exact (show ∀ a b : Bool, (a ^^ (b ^^ a)) = b by decide) _ _
  · rw [dot_plus, rhs]
    exact (show ∀ a b c : Bool, ((a ^^ (b ^^ c ^^ a)) ^^ c) = b by decide) _ _ _

/-- A replacement for each *used* equation suffices, regardless of
    whether the unused ones can be expressed in the new row space. -/
theorem replaceUsed (a : Matrix m n) (b : Vec m) (next : Matrix p n) (rhs : Vec p)
    (used : Vec m) (c : Matrix m p)
    (rows : ∀ j, used j = true → combine (c j) next = a j)
    (bits : ∀ j, used j = true → dot (c j) rhs = b j) :
    combine (combine used c) next = combine used a ∧
    dot (combine used c) rhs = dot used b := by
  have pick (u v : Vec m) (h : ∀ i, used i = true → u i = v i) : dot used u = dot used v := by
    unfold dot
    congr 1
    funext i
    cases e : used i
    · rfl
    · rw [h i e]
  constructor
  · funext j
    unfold combine
    change dot (combine used c) _ = _
    rw [dot_combine]
    apply pick
    exact fun i hi => congrFun (rows i hi) j
  · rw [dot_combine]
    exact pick _ _ bits

theorem associate (a : Matrix k m) (b : Matrix m n) (c : Matrix n p) :
    compose (compose a b) c = compose a (compose b c) :=
  matrix_ext fun _ => by simp only [mul_compose]

/-- If the prior factor and the full affine substitution check, the
    product M C checks directly. It bears the new branch and column
    identity. A feasible current witness is part of checkMap. -/
theorem composeFactor (old : System m n k) (next : System p q k)
    (answer : Vec k) (w : Factor m n k)
    (d : Matrix n q) (c : Matrix m p) (z : Vec n) (x : Vec q)
    (valid : checkFactor old answer w = true) (mapped : checkMap old next d c z x = true) :
    checkFactor next answer ⟨next.index, x, compose w.mix c⟩ = true := by
  obtain ⟨ab, ans⟩ := Bool.and_eq_true_iff.mp valid
  obtain ⟨_, rows⟩ := Bool.and_eq_true_iff.mp ab
  have factor : old.f = compose w.mix old.a := (checkedRows _ _).mp rows
  obtain ⟨abc, shift⟩ := Bool.and_eq_true_iff.mp mapped
  obtain ⟨both, reading⟩ := Bool.and_eq_true_iff.mp abc
  obtain ⟨one, rhs⟩ := Bool.and_eq_true_iff.mp both
  obtain ⟨live, linear⟩ := Bool.and_eq_true_iff.mp one
  have equations : compose old.a d = compose c next.a := (checkedRows _ _).mp linear
  have changed : compose old.f d = next.f := (checkedRows _ _).mp reading
  have current : next.f = compose (compose w.mix c) next.a := by
    rw [← changed, factor, associate, equations, associate w.mix c]
  have bit : plus (mul (compose w.mix c) next.b) next.offset = answer := by
    rw [mul_compose, ← equal shift, factor, mul_compose]
    rw [← equal ans, ← equal rhs, mul_plus]
    funext i
    exact (Bool.xor_assoc _ _ _).symm
  unfold checkFactor
  simp only [Bool.and_eq_true_iff]
  exact ⟨⟨⟨sameIndex _, live⟩, (checkedRows _ _).mpr current⟩, equalVec bit⟩

end Entalith.Binary.Change
