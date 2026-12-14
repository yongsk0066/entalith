import library.Join
import library.wasm.Trace

namespace Entalith.Wasm.Trace

abbrev Choice := Event × Event

/-- Both observations must be possible, each on its own copy of the
    incoming memory. A common continuation may inspect the entire state. -/
def Every (c : Code) (Q : Memory → Prop) : List Choice → Memory → Prop
  | [], m => Q m
  | (left, right) :: rest, m =>
    (∃ n, Effect c m n left ∧ Every c Q rest n) ∧
    (∃ n, Effect c m n right ∧ Every c Q rest n)

/-- Failure stays in the state space. Dropping a failed branch would
    let an impossible observation prove a continuation vacuously. -/
def choose (c : Code) (p : Choice) (left : Bool) (s : Option Memory) : Option Memory :=
  s.bind fun m => advance c m (if left then p.1 else p.2)

def holds (P : Memory → Prop) : Option Memory → Prop
  | some m => P m
  | none => False

theorem expand_iff {c : Code} (typed : WellTyped c) (Q : Memory → Prop)
    (xs : List Choice) (s : Option Memory) :
    Join.expand (choose c) (holds Q) xs s ↔ holds (Every c Q xs) s := by
  induction xs generalizing s with
  | nil => cases s <;> exact Iff.rfl
  | cons pair xs ih =>
    obtain ⟨a,b⟩ := pair
    rw [Join.expand, ih, ih]
    cases s with
    | none => exact ⟨fun h => h.1, fun h => False.elim h⟩
    | some m =>
      have one (e : Event) :
          holds (Every c Q xs) (advance c m e) ↔ ∃ n, Effect c m n e ∧ Every c Q xs n := by
        simp only [← advance_iff typed]
        cases advance c m e <;> simp [holds]
      exact and_congr (one a) (one b)

/-- One continuation obligation for all reachable Wasm states. A real
    trap with the requested observation keeps its actual memory. -/
theorem joined_iff {c : Code} (typed : WellTyped c) (P Q : Memory → Prop)
    (xs : List Choice) :
    (∀ m, P m → Every c Q xs m) ↔
      ∀ t, Join.collect (choose c) xs (holds P) t → holds Q t := by
  constructor
  · intro direct
    apply (Join.exact_join (choose c) xs (holds P) (holds Q)).mp
    intro s h
    apply (expand_iff typed Q xs s).mpr
    cases s with
    | none => exact h
    | some m => exact direct m h
  · intro following m h
    exact (expand_iff typed Q xs (some m)).mp
      ((Join.rule (choose c) xs (holds P) (holds Q)).rebuild following (some m) h)

end Entalith.Wasm.Trace
