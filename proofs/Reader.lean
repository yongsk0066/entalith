import review.Reader

namespace Reader
open Entalith.Core Entalith.Projection

def Witness : Prop := ExistsIn (lower 17)
def Realization : Prop := ∀ w, lower 17 w → accepted 17 w
def Coverage : Prop := ∀ w, accepted 17 w → outer 17 w
def Split : Prop := ∀ w, outer 17 w → lower 17 w ∨ pending 17 w
def Left : Prop := Holds (agreement (lower 17) parse 0)
def Right : Prop := Holds (agreement (pending 17) parse 0)
def RightLater : Prop := Holds (agreement (pending 19) parse 0)

theorem witness : Witness := ⟨⟨17, .left⟩, rfl, rfl⟩
theorem realizeLeft : Realization := fun _ h => ⟨h.1, .inl h.2⟩

-- An interrupted plan can reuse its witness in the rival-exclusion route.
theorem liftSeen (seen : Witness) (link : Realization) : Feasible :=
  (realize (s := accepted 17) (lower := lower 17) link).rebuild seen

theorem cover : Coverage := by
  rintro w ⟨e, hl | hr⟩
  · exact ⟨e, fun bad => Word.noConfusion (hl.symm.trans bad)⟩
  · exact ⟨e, fun bad => Word.noConfusion (hr.symm.trans bad)⟩

theorem partition : Split := by
  rintro ⟨epoch, word⟩ ⟨e, ne⟩
  cases word with
  | left => exact .inl ⟨e, rfl⟩
  | right => exact .inr ⟨e, .inl rfl⟩
  | twin => exact .inr ⟨e, .inr rfl⟩
  | rival => exact False.elim (ne rfl)

theorem left : Left := by
  rintro ⟨_, word⟩ ⟨_, hw⟩ _
  change word = .left at hw
  subst word
  rfl

theorem rightAt (epoch : Nat) : Holds (agreement (pending epoch) parse 0) := by
  rintro ⟨_, word⟩ ⟨_, hw⟩ _
  change word = .right ∨ word = .twin at hw
  rcases hw with rfl | rfl <;> rfl

theorem right : Right := rightAt 17
theorem later : RightLater := rightAt 19

theorem join (seen : Witness) (lift : Realization) (complete : Coverage)
    (splitAB : Split) (branchA : Left) (branchB : Right) : GlobalBytes := by
  have h := covered (s := accepted 17) (lower := lower 17) (upper := outer 17)
    (a := lower 17) (b := pending 17) (observe := parse) (answer := 0)
    lift complete splitAB seen branchA branchB
  exact ⟨h.1, fun w hw => h.2 w hw trivial⟩

theorem conflict : Ambiguous :=
  ⟨⟨18, .left⟩, ⟨18, .rival⟩, ⟨rfl, .inl rfl⟩, ⟨rfl, .inr rfl⟩, by decide⟩

theorem noUniqueAt18 (p : Nat) : ¬ Unique conflicting parse p :=
  Conflict.excludes (show Conflict conflicting parse from conflict) p

end Reader
