import library.wasm.Trace

namespace Entalith.Wasm.Trace

/-- A prefix in the one fixed ABI. Its state must actually have been
    reached from the specified bytes, never from a supplied memory dump. -/
structure Checkpoint where
  build : List Nat
  name : List Nat
  image : Nat
  prior : List Event
  code : Code
  initial : Memory
  current : Memory
  loaded : start name image = some (code, initial)
  reached : scan code initial prior = some current

def save (build name : List Nat) (image : Nat) (prior : List Event) : Option Checkpoint :=
  match init : start name image with
  | none => none
  | some (code, m) =>
    match ran : scan code m prior with
    | none => none
    | some current => some ⟨build,name,image,prior,code,m,current,init,ran⟩

deriving instance DecidableEq for Event

def Checkpoint.matchesInput (s : Checkpoint) (build name : List Nat)
    (image : Nat) (events rest : List Event) : Bool :=
  decide (s.build = build ∧ s.name = name ∧ s.image = image ∧ s.prior ++ rest = events)

/-- A producer can suggest a checkpoint and a suffix. Changing the module,
    label, export or any prefix event forces a clean check. -/
def recheck (s : Checkpoint) (build name : List Nat)
    (image : Nat) (events rest : List Event) : Bool :=
  if s.matchesInput build name image events rest then
    (scan s.code s.current rest).isSome
  else check name image events

theorem recheck_eq (s : Checkpoint) (build name : List Nat)
    (image : Nat) (events rest : List Event) :
    recheck s build name image events rest = check name image events := by
  unfold recheck Checkpoint.matchesInput
  split
  · rename_i h
    obtain ⟨_,n,i,e⟩ := of_decide_eq_true h
    subst name image events
    simp only [check,s.loaded,Option.bind_some,scan_append,s.reached]
  · rfl

theorem recheck_iff (s : Checkpoint) (build name : List Nat)
    (image : Nat) (events rest : List Event) :
    recheck s build name image events rest = true ↔
      InProfile name image ∧ Contract build name image events := by
  rw [recheck_eq]
  exact ⟨checked build name image events, fun h => complete h.1 h.2⟩

/-- Number of event transitions attempted, including the first failure.
    This counts neither decoding nor proof checking. -/
def attempts (c : Code) (m : Memory) : List Event → Nat
  | [] => 0
  | e :: es =>
    match advance c m e with
    | none => 1
    | some next => attempts c next es + 1

theorem attempts_append {c : Code} {m mid : Memory} {xs : List Event}
    (ran : scan c m xs = some mid) (ys : List Event) :
    attempts c m (xs ++ ys) = xs.length + attempts c mid ys := by
  induction xs generalizing m with
  | nil =>
    have eq := Option.some.inj ran
    rw [eq, List.nil_append, List.length_nil, Nat.zero_add]
  | cons e es ih =>
    obtain ⟨n,h,rest⟩ := Option.bind_eq_some_iff.mp ran
    simp only [List.cons_append, List.length_cons, attempts, h, ih rest,
      Nat.succ_add, Nat.add_succ]

/-- A matching checkpoint skips exactly its successful prefix, even
    when the changed suffix fails before reaching its last event. -/
theorem Checkpoint.saved (s : Checkpoint) (rest : List Event) :
    attempts s.code s.initial (s.prior ++ rest) =
      s.prior.length + attempts s.code s.current rest :=
  attempts_append s.reached rest

end Entalith.Wasm.Trace
