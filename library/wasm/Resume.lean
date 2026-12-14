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
    recheck s build name image events rest = true ↔ Contract build name image events := by
  rw [recheck_eq]
  exact ⟨verified build name image events, complete⟩

end Entalith.Wasm.Trace
