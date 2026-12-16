import library.Projection

/- The prior theorem concerns the abstract inputs. A change is useful only
   with a separate existence proof and coverage of every current input. -/
namespace Entalith.Projection.Change
open Core

variable {X Y U V : Type}
variable {old : Y → Prop} {current kept extra : X → Prop}
variable {prior : Y → U} {read : X → V} {a : U} {b : V} {r : X → Y → Prop}

/-- Reuse just the agreement component. Neither the old witness nor the
    decision at the previous root is a premise. -/
theorem agreementOn (h : Holds (agreement old prior a))
    (cover : ∀ x, kept x → ∃ y, old y ∧ r x y)
    (preserve : ∀ x y, kept x → old y → r x y → prior y = a → read x = b) :
    Holds (agreement kept read b) := by
  apply bridge_sound (s := agreement old prior a)
    (r := fun x y => kept x ∧ old y ∧ r x y) _ h
  constructor
  · intro x hx
    obtain ⟨y, hy, related⟩ := cover x hx.1
    exact ⟨y, ⟨hy, trivial⟩, hx.1, hy, related⟩
  · exact fun x y linked => preserve x y linked.1 linked.2.1 linked.2.2

/-- The observation and even its type can change. Check the output map
    at the old answer as well as its action on permitted, related pairs. -/
theorem recode (h : Unique old prior a) (live : ExistsIn current)
    (cover : ∀ x, current x → ∃ y, old y ∧ r x y)
    (map : U → V) (answer : map a = b)
    (preserve : ∀ x y, current x → old y → r x y → read x = map (prior y)) :
    Unique current read b := by
  refine ⟨live, agreementOn h.2 cover ?_⟩
  intro x y hx hy related valid
  exact (preserve x y hx hy related).trans ((congrArg map valid).trans answer)

/-- Kept cases can use the old theorem. Added cases need fresh evidence.
    This covers partial overlap without deciding membership or requiring
    a disjoint partition. -/
theorem extend (h : Unique old prior a) (live : ExistsIn current)
    (partition : ∀ x, current x → kept x ∨ extra x)
    (cover : ∀ x, kept x → ∃ y, old y ∧ r x y)
    (preserve : ∀ x y, kept x → old y → r x y → prior y = a → read x = b)
    (newCases : Holds (agreement extra read b)) :
    Unique current read b :=
  ⟨live, (split read b partition).rebuild ⟨agreementOn h.2 cover preserve, newCases⟩⟩

theorem restrict {s : X → Prop} (h : Unique s read b) (live : ExistsIn current)
    (included : ∀ x, current x → s x) : Unique current read b :=
  ⟨live, (narrow read b included).rebuild h.2⟩

/-- No current solution can map to an impossible input. -/
theorem empty (h : ¬ ExistsIn old) (cover : ∀ x, current x → ∃ y, old y ∧ r x y) :
    ¬ ExistsIn current := by
  rintro ⟨x, hx⟩
  obtain ⟨y, hy, _⟩ := cover x hx
  exact h ⟨y, hy⟩

/-- For a conflict the direction of coverage reverses. A many-to-one
    output map can erase a conflict, so require separation explicitly. -/
theorem conflict (h : Conflict old prior)
    (realize : ∀ y, old y → ∃ x, current x ∧ r x y)
    (separate : ∀ x x' y y', r x y → r x' y' → prior y ≠ prior y' → read x ≠ read x') :
    Conflict current read := by
  obtain ⟨y, y', hy, hy', different⟩ := h
  obtain ⟨x, hx, xy⟩ := realize y hy
  obtain ⟨x', hx', xy'⟩ := realize y' hy'
  exact ⟨x, x', hx, hx', separate x x' y y' xy xy' different⟩

end Entalith.Projection.Change
