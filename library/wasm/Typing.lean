import library.wasm.Machine

namespace Entalith.Wasm

/-- Declarative typing for the fragment. All stack elements and locals
    are i32. A branch must leave the current block at its entry height. -/
inductive Signature (inside : Bool) : Op → Nat → Nat → Prop where
  | const (v : Word) (n : Nat) : Signature inside (.const v) n (n+1)
  | get (i : Local) (n : Nat) : Signature inside (.get i) n (n+1)
  | set (i : Local) (n : Nat) : Signature inside (.set i) (n+1) n
  | tee (i : Local) (n : Nat) : Signature inside (.tee i) (n+1) (n+1)
  | andOp (n : Nat) : Signature inside .band (n+2) (n+1)
  | add (n : Nat) : Signature inside .add (n+2) (n+1)
  | xorOp (n : Nat) : Signature inside .bxor (n+2) (n+1)
  | eqz (n : Nat) : Signature inside .eqz (n+1) (n+1)
  | load (off : Word) (n : Nat) : Signature inside (.load8 off) (n+1) (n+1)
  | store (off : Word) (n : Nat) : Signature inside (.store8 off) (n+2) n
  | branch (h : inside = true) : Signature inside .brIf 1 0

inductive Typed (inside : Bool) : List Op → Nat → Nat → Prop where
  | nil (n : Nat) : Typed inside [] n n
  | cons {op : Op} {ops : List Op} {n k m : Nat}
      (head : Signature inside op n k) (tail : Typed inside ops k m) :
      Typed inside (op :: ops) n m

def WellTyped (c : Code) : Prop :=
  Typed false c.setup 0 0 ∧ Typed true c.body 0 0 ∧ Typed false c.finish 0 1

theorem advance_iff (inside : Bool) (op : Op) (n k : Nat) :
    advance inside op n = some k ↔ Signature inside op n k := by
  constructor
  · intro h
    cases op <;> cases n with
    | zero => simp only [advance, reduceCtorEq, Option.some.injEq] at h <;>
        first | contradiction | (subst k; constructor)
    | succ n =>
      cases n <;> simp only [advance, reduceCtorEq, Option.some.injEq] at h <;>
        first | contradiction | (subst k; constructor) |
          (cases inside <;> simp at h; subst k; exact .branch rfl)
  · intro h
    cases h <;> try rfl
    rename_i h
    subst inside
    rfl

theorem height_iff (inside : Bool) (ops : List Op) (n k : Nat) :
    height inside ops n = some k ↔ Typed inside ops n k := by
  constructor
  · induction ops generalizing n with
    | nil =>
      intro h
      have eq : n = k := Option.some.inj h
      exact eq ▸ Typed.nil n
    | cons op ops ih =>
      intro h
      obtain ⟨j,hj,hk⟩ := Option.bind_eq_some_iff.mp h
      exact .cons ((advance_iff _ _ _ _).mp hj) (ih j hk)
  · intro h
    induction h with
    | nil => rfl
    | cons head _ ih =>
      rw [height, (advance_iff _ _ _ _).mpr head]
      exact ih

theorem checked_iff (c : Code) : valid c = true ↔ WellTyped c := by
  unfold valid WellTyped
  simp only [Bool.and_eq_true_iff, decide_eq_true_eq, height_iff, and_assoc]

/-- Exactly the failing addresses of memory operations. -/
def OutOfBounds (m : Memory) (f : Frame) (op : Op) : Prop :=
  match op, f.stack with
  | .load8 off, addr :: _ | .store8 off, _ :: addr :: _ => m.size ≤ off.val + addr.val
  | _, _ => False

theorem trap_iff (m : Memory) (f : Frame) (op : Op) :
    step m f op = .trap ↔ OutOfBounds m f op := by
  obtain ⟨a,b,t,s⟩ := f
  cases op <;> cases s with
  | nil => simp [step, OutOfBounds]
  | cons u s =>
    cases s <;> simp [step, OutOfBounds] <;> split <;> simp_all

private theorem peel {s : List Word} {k : Nat} (h : s.length = k+1) :
    ∃ x xs, s = x :: xs ∧ xs.length = k := by
  cases s with
  | nil => contradiction
  | cons x xs => exact ⟨x,xs,rfl,Nat.succ.inj h⟩

/-- A well-typed instruction either produces the promised stack shape,
    leaves its empty label or faults at an actual memory access. -/
theorem progress {inside : Bool} {op : Op} {n k : Nat}
    (typing : Signature inside op n k) (m : Memory) (f : Frame) (h : f.stack.length = n) :
    match step m f op with
    | .next g _ => g.stack.length = k
    | .jump g => inside = true ∧ g.stack = []
    | .trap => OutOfBounds m f op
    | .invalid => False := by
  obtain ⟨a,b,t,s⟩ := f
  change s.length = n at h
  cases typing with
  | const | get => exact congrArg Nat.succ h
  | set i =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    cases i <;> exact hx
  | tee i =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    cases i <;> exact congrArg Nat.succ hx
  | andOp | add | xorOp =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    obtain ⟨y,ys,rfl,hy⟩ := peel hx
    exact congrArg Nat.succ hy
  | eqz =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    exact congrArg Nat.succ hx
  | load off =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    by_cases ok : off.val + x.val < m.size
    · simp only [step, ite_eq_left ok]
      exact congrArg Nat.succ hx
    · simp only [step, ite_eq_right ok, OutOfBounds]
      exact Nat.le_of_not_lt ok
  | store off =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    obtain ⟨y,ys,rfl,hy⟩ := peel hx
    by_cases ok : off.val + y.val < m.size
    · simp only [step, ite_eq_left ok]
      exact hy
    · simp only [step, ite_eq_right ok, OutOfBounds]
      exact Nat.le_of_not_lt ok
  | branch allowed =>
    obtain ⟨x,xs,rfl,hx⟩ := peel h
    have e : xs = [] := List.eq_nil_of_length_eq_zero hx
    subst xs
    by_cases zero : x.val = 0
    · simp only [step, ite_eq_left zero]; rfl
    · simp only [step, ite_eq_right zero]
      exact ⟨allowed, trivial⟩

end Entalith.Wasm
