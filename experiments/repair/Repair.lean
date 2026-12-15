import Init

/- A model of edits after classification. Only replace evidence bytes.
   Pass untouched regions through in order. Keep claim selection separate
   from the editable document and require a fresh proof of the result. -/
namespace Entalith.Repair

inductive Byte where
  | fixed (n : Nat)
  | evidence (n : Nat)
  deriving DecidableEq

abbrev File := List Byte

def fixed (xs : File) : List Nat :=
  xs.filterMap fun
    | .fixed n => some n
    | .evidence _ => none

structure Edit where
  gap : Nat
  before : List Nat
  after : List Nat

/-- Gaps count from the previous edit's end in the original file. -/
def patch : List Edit → File → Option File
  | [], xs => some xs
  | e :: tail, xs =>
    let rest := xs.drop e.gap
    if e.gap ≤ xs.length ∧ rest.take e.before.length = e.before.map Byte.evidence then
      (patch tail (rest.drop e.before.length)).map fun ys =>
        xs.take e.gap ++ e.after.map Byte.evidence ++ ys
    else none

private theorem parts (xs ys : File) : fixed (xs ++ ys) = fixed xs ++ fixed ys := by
  simp [fixed]

private theorem evidenceOnly (bytes : List Nat) : fixed (bytes.map Byte.evidence) = [] := by
  simp [fixed]

theorem preserves (es : List Edit) (x y : File) (h : patch es x = some y) :
    fixed y = fixed x := by
  induction es generalizing x y with
  | nil => simp [patch] at h; exact congrArg fixed h.symm
  | cons e tail ih =>
    simp only [patch] at h
    split at h
    · rename_i ok
      obtain ⟨z, hz, rfl⟩ := Option.map_eq_some_iff.mp h
      have splitFile := List.take_append_drop e.before.length (x.drop e.gap)
      rw [ok.2] at splitFile
      have region := congrArg fixed splitFile
      rw [parts, evidenceOnly, List.nil_append] at region
      rw [parts, parts, evidenceOnly, List.append_nil, ih _ _ hz, region, ← parts, List.take_append_drop]
    · contradiction

structure Context where
  lifetime : Nat
  version : Nat
  serial : Nat
  inputs : List Nat
  goal : List Nat
  policy : List Nat
  deriving DecidableEq

structure Offer where
  captured : Context
  saved : File
  script : List Edit

def resolve (o : Offer) (now : Context) (current : File) : Option File :=
  if o.captured = now ∧ o.saved = current then patch o.script current else none

theorem stale (o : Offer) (now : Context) (current : File)
    (h : o.captured ≠ now ∨ o.saved ≠ current) : resolve o now current = none := by
  unfold resolve
  split
  · rename_i ok
    exact False.elim (h.elim (· ok.1) (· ok.2))
  · rfl

/-- Even after undo, a serial advanced by invalidation or consumption
    stays ineligible under any further monotone advancement. -/
theorem retired (o : Offer) (now later : Context) (current : File)
    (h : o.captured.serial < now.serial) (k : now.serial ≤ later.serial) :
    resolve o later current = none := by
  apply stale
  exact .inl fun eq => (Nat.ne_of_lt (Nat.lt_of_lt_of_le h k)) (congrArg Context.serial eq)

/-- The fresh result is a hypothesis. The edit mechanism cannot supply it.
    Claim can depend on every protected byte, the goal and the policy. -/
theorem original (Claim : List Nat → List Nat → List Nat → Prop)
    (o : Offer) (now : Context) (current edited : File)
    (h : resolve o now current = some edited)
    (checked : Claim now.goal now.policy (fixed edited)) :
    Claim o.captured.goal o.captured.policy (fixed o.saved) := by
  unfold resolve at h
  split at h
  · rename_i ok
    rw [ok.1, ok.2, ← preserves _ _ _ h]
    exact checked
  · contradiction

end Entalith.Repair
