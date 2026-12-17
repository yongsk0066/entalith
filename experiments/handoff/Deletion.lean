import experiments.maintenance.Range

/- Explanations for one reading bit on one live branch. Neutralize exactly
   one occurrence, retaining all row numbers and the affine right side. -/
namespace Entalith.Binary.Change
open Projection

variable {m n k : Nat}

def clearAt (j : Fin m) (u : Vec m) : Vec m := fun t => if t = j then false else u t

def withoutRow (s : System m n k) (i : Fin k) (j : Fin m) : System m n 1 :=
  ⟨s.index, s.distinct, fun r => if r = j then zero else s.a r, clearAt j s.b,
   fun _ => s.f i, fun _ => s.offset i⟩

def bitFactor (s : System m n k) (i : Fin k) (v : Bool) (u : Vec m) : Prop :=
  s.f i = combine u s.a ∧ (dot u s.b ^^ s.offset i) = v

private theorem cleared (j : Fin m) (x y : Vec m) :
    dot (clearAt j x) y = dot x (clearAt j y) := by
  unfold dot
  congr 1
  funext r
  by_cases h : r = j
  · simp only [clearAt, ite_eq_left h, Bool.false_and, Bool.and_false]
  · simp only [clearAt, ite_eq_right h]

theorem stillFeasible (s : System m n k) (i : Fin k) (j : Fin m) (x : Vec n)
    (h : s.feasible x) : (withoutRow s i j).feasible x := by
  funext r
  by_cases eq : r = j
  · simp only [mul, withoutRow, ite_eq_left eq, dot_zero, clearAt]
  · simp only [mul, withoutRow, ite_eq_right eq, clearAt]
    exact congrFun h r

/-- A combination avoiding j exists precisely when the same bit still
    follows after deletion. The witness prevents vacuous inference. -/
theorem bypass (s : System m n k) (i : Fin k) (j : Fin m) (v : Bool)
    (live : ExistsIn s.feasible) :
    (∃ u, bitFactor s i v u ∧ u j = false) ↔
      Unique (withoutRow s i j).feasible (withoutRow s i j).output (fun _ => v) := by
  let t := withoutRow s i j
  have rows (u : Vec m) : combine (clearAt j u) s.a = combine u t.a := by
    funext z
    unfold combine
    rw [cleared]
    apply congrArg (dot u)
    funext r
    by_cases h : r = j <;> simp only [clearAt, t, withoutRow, h, ↓reduceIte, zero]
  constructor
  · rintro ⟨u, ⟨read, rhs⟩, skipped⟩
    have id : clearAt j u = u := by
      funext r
      by_cases h : r = j
      · subst r
        simp only [clearAt, ite_true, skipped]
      · simp only [clearAt, ite_eq_right h]
    obtain ⟨x,hx⟩ := live
    refine ⟨⟨x, stillFeasible s i j x hx⟩, ?_⟩
    intro y hy _
    funext z
    change (dot (s.f i) y ^^ s.offset i) = v
    change mul t.a y = clearAt j s.b at hy
    rw [read, ← id, rows, dot_combine, hy, ← cleared, id, rhs]
  · intro h
    obtain ⟨w, ok⟩ := (factors t _).mpr h
    obtain ⟨ab, ans⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨_, linear⟩ := Bool.and_eq_true_iff.mp ab
    refine ⟨clearAt j (w.mix 0), ⟨?_, ?_⟩, ?_⟩
    · rw [rows]
      exact equal (Finite.of_all linear 0)
    · rw [cleared]
      exact congrFun (equal ans) 0
    · simp only [clearAt, ite_true]

private theorem splitWords {n : Nat} (p : Vec n → Prop) (choose : ∀ x, p x ∨ ¬ p x) :
    (∀ x, p x) ∨ ∃ x, ¬ p x := by
  induction n with
  | zero =>
    rcases choose zero with h | h
    · left
      intro x
      rw [show x = zero from funext fun i => Fin.elim0 i]
      exact h
    · exact .inr ⟨zero,h⟩
  | succ n ih =>
    let add := fun (b : Bool) (x : Vec n) => (fun i => Fin.cases b x i : Vec (n+1))
    have each (b : Bool) := ih (fun x => p (add b x)) (fun x => choose _)
    rcases each false with clear | ⟨x,hx⟩
    · rcases each true with set | ⟨x,hx⟩
      · left
        intro y
        let tail : Vec n := fun i => y i.succ
        have eta : y = add (y 0) tail := by
          funext i
          cases i using Fin.cases <;> rfl
        rw [eta]
        cases y 0
        · exact clear tail
        · exact set tail
      · exact .inr ⟨add true x,hx⟩
    · exact .inr ⟨add false x,hx⟩

/-- This bidirectional statement concerns all factors of the selected bit.
    No assumption is made about which pair a producer will find. -/
theorem requiredIffConflict (s : System m n k) (i : Fin k) (j : Fin m)
    (answer : Vec k) (w : Factor m n k) (checked : checkFactor s answer w = true) :
    (∀ u, bitFactor s i (answer i) u → u j = true) ↔
      Conflict (withoutRow s i j).feasible (withoutRow s i j).output := by
  let t := withoutRow s i j
  have prior := (factor_sound s answer w checked).2
  obtain ⟨x,hx⟩ := prior.1
  have left : t.output x = fun _ => answer i := funext fun _ => congrFun (prior.2 x hx trivial) i
  constructor
  · intro all
    let p := fun y => t.feasible y → t.output y = fun _ => answer i
    have choose (y) : p y ∨ ¬ p y := by
      cases ha : same (mul t.a y) t.b with
      | false =>
        left
        intro h
        rw [show mul t.a y = t.b from h, same_self] at ha
        cases ha
      | true =>
        cases hb : same (t.output y) (fun _ => answer i) with
        | true => exact .inl (fun _ => equal hb)
        | false =>
          right
          intro h
          rw [h (equal ha), same_self] at hb
          cases hb
    rcases splitWords p choose with good | ⟨y,bad⟩
    · obtain ⟨u, ok, skipped⟩ := (bypass s i j _ prior.1).mpr
        ⟨⟨x,stillFeasible s i j x hx⟩, fun y hy _ => good y hy⟩
      exact False.elim (Bool.false_ne_true (skipped.symm.trans (all u ok)))
    · cases h : same (mul t.a y) t.b with
      | true =>
        exact ⟨x,y,stillFeasible s i j x hx,equal h,fun eq => bad (fun _ => eq.symm.trans left)⟩
      | false =>
        exfalso
        apply bad
        intro hy
        rw [show mul t.a y = t.b from hy, same_self] at h
        cases h
  · intro conflict u valid
    cases h : u j with
    | true => rfl
    | false =>
      exact False.elim (conflict.excludes _ ((bypass s i j _ prior.1).mp ⟨u,valid,h⟩))

end Entalith.Binary.Change
