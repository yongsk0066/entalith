import Init

/- Count service turns, not time, while a document key stays pending.
   Replacements leave its position unchanged. We even allow arbitrary
   promotion among later keys whenever the overtaking limit permits it. -/
namespace Entalith.Service

structure Queue where
  keys : List Nat
  streak : Nat

def ahead (key : Nat) : List Nat → Nat
  | [] => 0
  | k :: ks => if k = key then 0 else ahead key ks + 1

theorem inside {key : Nat} {xs : List Nat} (h : key ∈ xs) :
    ahead key xs < xs.length := by
  induction xs with
  | nil => simp at h
  | cons x xs ih =>
    by_cases e : x = key
    · simp [ahead, e]
    · have rest : key ∈ xs := (List.mem_cons.mp h).resolve_left (Ne.symm e)
      simpa [ahead, e] using (Nat.succ_lt_succ (ih rest))

private theorem appendAfter {key : Nat} {xs : List Nat} (ys : List Nat) (h : key ∈ xs) :
    ahead key (xs ++ ys) = ahead key xs := by
  induction xs with
  | nil => simp at h
  | cons x xs ih =>
    by_cases e : x = key
    · simp [ahead, e]
    · have rest : key ∈ xs := (List.mem_cons.mp h).resolve_left (Ne.symm e)
      simp [ahead, e, ih rest]

private theorem removeOther {key k : Nat} (left right : List Nat) (other : k ≠ key) :
    ahead key (left ++ right) ≤ ahead key (left ++ k :: right) := by
  induction left with
  | nil => simp [ahead, other]
  | cons x xs ih =>
    by_cases e : x = key <;> simp [ahead, e, ih]

/-- A trace ends when the monitored key is withdrawn or served.
    Cost counts other jobs taken for service. A new key joins at the end. -/
inductive Move (key : Nat) : Queue → Nat → Queue → Prop
  | append (xs : List Nat) (s k) (room : xs.length < 33) :
    Move key ⟨xs, s⟩ 0 ⟨xs ++ [k], s⟩
  | replace (q) : Move key q 0 q
  | drop (l r s k) (other : k ≠ key) : Move key ⟨l ++ k :: r, s⟩ 0 ⟨l ++ r, s⟩
  | first (r s k) (other : k ≠ key) : Move key ⟨k :: r, s⟩ 1 ⟨r, 0⟩
  | promote (h l r s k) (other : k ≠ key) (room : s < 4) :
    Move key ⟨h :: (l ++ k :: r), s⟩ 1 ⟨h :: (l ++ r), s + 1⟩

def remaining (key : Nat) (q : Queue) : Nat := 5 * ahead key q.keys + (4 - q.streak)

theorem decreases {key cost : Nat} {q q' : Queue}
    (move : Move key q cost q') (pending : key ∈ q.keys) :
    key ∈ q'.keys ∧ cost + remaining key q' ≤ remaining key q := by
  cases move with
  | append xs s k _ =>
    have h : key ∈ xs := pending
    simp [remaining, h, appendAfter [k] h]
  | replace _ => simp [pending]
  | drop l r s k other =>
    have less := removeOther l r other
    simp [Ne.symm other] at pending
    exact ⟨by simpa using pending, by simp only [remaining]; omega⟩
  | first r s k other =>
    simp [Ne.symm other] at pending
    exact ⟨pending, by simp only [remaining, ahead, ite_eq_right other]; omega⟩
  | promote h l r s k other room =>
    have less := removeOther (h :: l) r other
    simp only [List.cons_append] at less
    simp [Ne.symm other] at pending
    exact ⟨by simpa using pending, by simp only [remaining]; omega⟩

inductive Wait (key : Nat) : Queue → Nat → Queue → Prop
  | stop (q) : Wait key q 0 q
  | next {q q' last n m} (one : Move key q n q') (rest : Wait key q' m last) :
      Wait key q (n + m) last

theorem turns {key count : Nat} {q last : Queue}
    (trace : Wait key q count last) (pending : key ∈ q.keys) :
    count + remaining key last ≤ remaining key q := by
  induction trace with
  | stop q => simp
  | next one _ ih =>
    obtain ⟨still, bound⟩ := decreases one pending
    have := ih still
    omega

private theorem full {key cost : Nat} {q q' : Queue}
    (move : Move key q cost q') (capacity : q.keys.length = 33) :
    (cost = 0 ∧ q' = q) ∨ (cost ≤ 1 ∧ q'.keys.length ≤ 32) := by
  cases move with
  | append xs _ _ room => exact (Nat.ne_of_lt room capacity).elim
  | replace _ => exact .inl ⟨rfl, rfl⟩
  | _ =>
    right
    simp only [List.length_cons, List.length_append] at capacity ⊢
    constructor <;> omega

/-- With 33 pending keys, any first service must leave at most 32.
    Exclude any call already active. Service progress is a separate assumption. -/
theorem bounded {key count : Nat} {q last : Queue} (capacity : q.keys.length ≤ 33)
    (trace : Wait key q count last) (pending : key ∈ q.keys) : count ≤ 160 := by
  induction trace with
  | stop _ => simp
  | @next q next last n m one rest ih =>
    obtain ⟨still, bound⟩ := decreases one pending
    have upper := turns rest still
    have pos := inside pending
    have pos' := inside still
    unfold remaining at bound upper
    by_cases h : q.keys.length = 33
    · rcases full one h with ⟨zero, rfl⟩ | ⟨_, _⟩
      · simpa [zero] using ih capacity still
      · omega
    · omega

end Entalith.Service

#print axioms Entalith.Service.inside
#print axioms Entalith.Service.decreases
#print axioms Entalith.Service.turns
#print axioms Entalith.Service.bounded
