import library.wasm.Typing

namespace Entalith.Wasm

/-- An unbudgeted evaluation records the number of operations it took.
    Only a genuine memory fault can produce a trap. -/
inductive Exit where
  | normal (m : Memory) (f : Frame)
  | fault (m : Memory)

inductive Steps (inside : Bool) : List Op → Memory → Frame → Nat → Exit → Prop where
  | nil (m : Memory) (f : Frame) : Steps inside [] m f 0 (.normal m f)
  | next {m m' : Memory} {f g : Frame} {op : Op} {ops : List Op} {cost : Nat} {out : Exit}
      (first : step m f op = .next g m') (rest : Steps inside ops m' g cost out) :
      Steps inside (op :: ops) m f (cost+1) out
  | jump {m : Memory} {f g : Frame} {op : Op} {ops : List Op}
      (label : inside = true) (take : step m f op = .jump g) :
      Steps inside (op :: ops) m f 1 (.normal m g)
  | trap {m : Memory} {f : Frame} {op : Op} {ops : List Op}
      (bad : OutOfBounds m f op) : Steps inside (op :: ops) m f 1 (.fault m)

def Exit.toRun (left : Nat) : Exit → Run
  | .normal m f => .done left m f
  | .fault m => .trap m

theorem Steps.budget {inside : Bool} {ops : List Op} {m : Memory}
    {f : Frame} {cost : Nat} {out : Exit} (h : Steps inside ops m f cost out) (fuel : Nat) :
    run inside m ops fuel f =
      if cost ≤ fuel then out.toRun (fuel - cost) else .exhausted := by
  induction h generalizing fuel with
  | nil => rfl
  | next first _ ih =>
    cases fuel with
    | zero => rfl
    | succ fuel =>
      rw [run, first]
      simp only [Nat.succ_le_succ_iff, Nat.succ_sub_succ_eq_sub]
      exact ih fuel
  | jump label take =>
    subst inside
    cases fuel with
    | zero => rfl
    | succ fuel => rw [run,take]; rfl
  | trap bad =>
    cases fuel with
    | zero => rfl
    | succ fuel => rw [run, (trap_iff _ _ _).mpr bad]; rfl

def Exit.shaped (k : Nat) : Exit → Prop
  | .normal _ f => f.stack.length = k
  | .fault _ => True

/-- A typed list always has a finite derivation. In particular it cannot
    fail because of a missing operand or a nonexistent jump target. -/
theorem Typed.total {inside : Bool} {ops : List Op} {n k : Nat}
    (h : Typed inside ops n k) (label : inside = true → k = 0)
    (m : Memory) (f : Frame) (shape : f.stack.length = n) :
    ∃ cost out, Steps inside ops m f cost out ∧ cost ≤ ops.length ∧ out.shaped k := by
  induction h generalizing m f with
  | nil => exact ⟨_,_,.nil m f,Nat.le_refl 0,shape⟩
  | @cons op ops n j k head _ ih =>
    have safe := progress head m f shape
    cases eq : step m f op with
    | invalid => rw [eq] at safe; exact False.elim safe
    | trap => exact ⟨_,_,.trap ((trap_iff _ _ _).mp eq), Nat.succ_le_succ (Nat.zero_le _), trivial⟩
    | jump g =>
      rw [eq] at safe
      obtain ⟨enabled,empty⟩ := safe
      exact ⟨_,_,.jump enabled eq,Nat.succ_le_succ (Nat.zero_le _),
        by simp [Exit.shaped,empty,label enabled]⟩
    | next g after =>
      rw [eq] at safe
      obtain ⟨cost,out,steps,bound,post⟩ := ih label after g safe
      exact ⟨_,_,.next eq steps,Nat.succ_le_succ bound,post⟩

/-- Big-step invocation, independent of the checking budget. Each normal
    boundary transfers both locals and the actual memory to its successor. -/
inductive Executes (c : Code) (m : Memory) (x y : Word) : Nat → Outcome → Prop where
  | setupTrap {a : Nat} {m₁ : Memory}
      (pre : Steps false c.setup m ⟨x,y,0,[]⟩ a (.fault m₁)) :
      Executes c m x y a (.trap m₁)
  | blockTrap {a b : Nat} {m₁ m₂ : Memory} {f : Frame}
      (pre : Steps false c.setup m ⟨x,y,0,[]⟩ a (.normal m₁ f))
      (body : Steps true c.body m₁ f b (.fault m₂)) :
      Executes c m x y (a+b) (.trap m₂)
  | finishTrap {a b d : Nat} {m₁ m₂ m₃ : Memory} {f g : Frame}
      (pre : Steps false c.setup m ⟨x,y,0,[]⟩ a (.normal m₁ f))
      (body : Steps true c.body m₁ f b (.normal m₂ g))
      (post : Steps false c.finish m₂ g d (.fault m₃)) :
      Executes c m x y (a+b+d) (.trap m₃)
  | returned {a b d : Nat} {m₁ m₂ m₃ : Memory} {f g : Frame} {u v t z : Word}
      (pre : Steps false c.setup m ⟨x,y,0,[]⟩ a (.normal m₁ f))
      (body : Steps true c.body m₁ f b (.normal m₂ g))
      (post : Steps false c.finish m₂ g d (.normal m₃ ⟨u,v,t,[z]⟩)) :
      Executes c m x y (a+b+d) (.returned z m₃)

def Code.bound (c : Code) := c.setup.length + c.body.length + c.finish.length

theorem WellTyped.total {c : Code} (ok : WellTyped c) (m : Memory) (x y : Word) :
    ∃ cost out, Executes c m x y cost out ∧ cost ≤ c.bound := by
  obtain ⟨s,b,f⟩ := ok
  unfold Code.bound
  obtain ⟨u,o,h,ub,us⟩ := s.total (fun _ => rfl) m ⟨x,y,0,[]⟩ rfl
  cases o with
  | fault mem => exact ⟨_,_,.setupTrap h,by omega⟩
  | normal mem fr =>
    obtain ⟨v,p,k,vb,vs⟩ := b.total (fun _ => rfl) mem fr us
    cases p with
    | fault mem' => exact ⟨_,_,.blockTrap h k,by omega⟩
    | normal mem' fr' =>
      obtain ⟨w,q,j,wb,ws⟩ := f.total (by intro h; contradiction) mem' fr' vs
      cases q with
      | fault last => exact ⟨_,_,.finishTrap h k j,by omega⟩
      | normal last final =>
        obtain ⟨a,b,t,stack⟩ := final
        change stack.length = 1 at ws
        cases stack with
        | nil => contradiction
        | cons z rest =>
          have empty : rest = [] := List.eq_nil_of_length_eq_zero (Nat.succ.inj ws)
          subst rest
          exact ⟨_,_,.returned h k j,by omega⟩

theorem Executes.budget {c : Code} {m : Memory} {x y : Word} {cost : Nat}
    {out : Outcome} (h : Executes c m x y cost out) (fuel : Nat) :
    invoke c m fuel x y = if cost ≤ fuel then out else .exhausted := by
  cases h with
  | setupTrap pre =>
    rw [invoke, pre.budget]
    by_cases ok : cost ≤ fuel <;> simp [ok, Exit.toRun]
  | @blockTrap a b _ _ _ pre body =>
    rw [invoke, pre.budget]
    by_cases u : a ≤ fuel
    · simp only [ite_eq_left u, Exit.toRun, enterBlock, body.budget]
      by_cases v : b ≤ fuel - a
      · rw [ite_eq_left v, ite_eq_left (show a + b ≤ fuel by omega)]
      · rw [ite_eq_right v, ite_eq_right (show ¬ a + b ≤ fuel by omega)]
    · rw [ite_eq_right u, ite_eq_right (show ¬ a + b ≤ fuel by omega)]
  | @finishTrap a b d _ _ _ _ _ pre body post
  | @returned a b d _ _ _ _ _ _ _ _ _ pre body post =>
    rw [invoke, pre.budget]
    by_cases u : a ≤ fuel
    · simp only [ite_eq_left u, Exit.toRun, enterBlock, body.budget]
      by_cases v : b ≤ fuel - a
      · simp only [ite_eq_left v, Exit.toRun, finishCall, post.budget]
        by_cases w : d ≤ fuel - a - b
        · rw [ite_eq_left w, ite_eq_left (show a + b + d ≤ fuel by omega)]
        · rw [ite_eq_right w, ite_eq_right (show ¬ a + b + d ≤ fuel by omega)]
      · rw [ite_eq_right v, ite_eq_right (show ¬ a + b + d ≤ fuel by omega)]
    · rw [ite_eq_right u, ite_eq_right (show ¬ a + b + d ≤ fuel by omega)]

theorem Executes.finished {c : Code} {m : Memory} {x y : Word} {n : Nat}
    {out : Outcome} (h : Executes c m x y n out) :
    out ≠ .exhausted ∧ out ≠ .invalid := by
  cases h <;> exact ⟨by intro e; contradiction, by intro e; contradiction⟩

/-- Budget exhaustion at one bound does not decide divergence. -/
def Diverges (c : Code) (m : Memory) (x y : Word) : Prop :=
  ∀ fuel, invoke c m fuel x y = .exhausted

theorem terminates {c : Code} (ok : WellTyped c) (m : Memory) (x y : Word) :
    ¬ Diverges c m x y := by
  obtain ⟨cost,out,h,le⟩ := ok.total m x y
  intro diverges
  have eq := diverges c.bound
  rw [h.budget, ite_eq_left le] at eq
  exact h.finished.1 eq

/-- A completed evaluation is equivalent to a derivation with that result
    and cost within budget. The reverse direction works at every larger fuel. -/
theorem evaluation_iff {c : Code} {m : Memory} {x y : Word} {fuel : Nat}
    {out : Outcome} (ok : WellTyped c) (complete : out ≠ .exhausted) :
    invoke c m fuel x y = out ↔ ∃ cost, Executes c m x y cost out ∧ cost ≤ fuel := by
  constructor
  · obtain ⟨cost,actual,h,_⟩ := ok.total m x y
    rw [h.budget]
    split
    · intro eq; subst out; exact ⟨cost,h,by assumption⟩
    · exact fun eq => False.elim (complete eq.symm)
  · rintro ⟨cost,h,le⟩
    rw [h.budget, ite_eq_left le]

theorem Executes.unique {c : Code} {m : Memory} {x y : Word} {i j : Nat} {p q : Outcome}
    (first : Executes c m x y i p) (second : Executes c m x y j q) : i = j ∧ p = q := by
  have a := (first.budget i).symm.trans (second.budget i)
  have b := (second.budget j).symm.trans (first.budget j)
  rw [ite_eq_left (Nat.le_refl i)] at a
  rw [ite_eq_left (Nat.le_refl j)] at b
  by_cases hi : j ≤ i
  · rw [ite_eq_left hi] at a
    by_cases hj : i ≤ j
    · exact ⟨Nat.le_antisymm hj hi,a⟩
    · rw [ite_eq_right hj] at b
      exact False.elim (second.finished.1 b)
  · rw [ite_eq_right hi] at a
    exact False.elim (first.finished.1 a)

end Entalith.Wasm
