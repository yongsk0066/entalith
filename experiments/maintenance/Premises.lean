import library.Projection

/- A separate, hypothetical question. An earlier test may no longer be
   justified. Nothing here authorizes using it in the current contract. -/
namespace Entalith.Projection.Premises

variable {X Y I : Type} {now : X → Prop} {read : X → Y} {answer : Y}
variable {test : I → X → Bool} {ids : List I}

/-- Each ID names an occurrence of a proposed extra premise. -/
def restrict (now : X → Prop) (test : I → X → Bool) (ids : List I) (x : X) : Prop :=
  now x ∧ ∀ i ∈ ids, test i x = true

private theorem rejects (x : X) (no : ¬ ∀ i ∈ ids, test i x = true) :
    ∃ i ∈ ids, test i x = false := by
  induction ids with
  | nil => exact False.elim (no (by simp))
  | cons i is ih =>
    cases h : test i x with
    | false => exact ⟨i, .head _, h⟩
    | true =>
      have rest : ¬ ∀ j ∈ is, test j x = true := by
        intro all
        apply no
        intro j hj
        rcases List.mem_cons.mp hj with e | mem
        · exact e ▸ h
        · exact all j mem
      obtain ⟨j, mem, fail⟩ := ih rest
      exact ⟨j, .tail _ mem, fail⟩

variable [DecidableEq Y]

/-- A surviving input and coverage of every rival are both required. -/
theorem sufficient :
    Unique (restrict now test ids) read answer ↔
    ExistsIn (restrict now test ids) ∧
    ∀ y, now y → read y ≠ answer → ∃ i ∈ ids, test i y = false := by
  constructor
  · rintro ⟨live, agreement⟩
    exact ⟨live, fun y hy bad => rejects y fun all => bad (agreement y ⟨hy, all⟩ trivial)⟩
  · rintro ⟨live, block⟩
    apply exclusion live
    rintro ⟨y, ⟨hy, all⟩, bad⟩
    obtain ⟨i, mem, fail⟩ := block y hy bad
    exact Bool.false_ne_true (fail.symm.trans (all i mem))

/-- To decide whether *any* subset suffices, try the entire list of
    tests passed by a single desired input. The same input must survive
    all the choices of separator, even when no input passes every test. -/
theorem selectable (available : List I) :
    (∃ chosen : List I, chosen ⊆ available ∧ Unique (restrict now test chosen) read answer) ↔
    ∃ x, now x ∧ read x = answer ∧
      ∀ y, now y → read y ≠ answer → ∃ i ∈ available, test i x = true ∧ test i y = false := by
  constructor
  · rintro ⟨chosen, sub, h⟩
    obtain ⟨x, hx⟩ := h.1
    refine ⟨x, hx.1, h.2 x hx trivial, ?_⟩
    intro y hy bad
    obtain ⟨i, mem, fail⟩ := (sufficient.mp h).2 y hy bad
    exact ⟨i, sub mem, hx.2 i mem, fail⟩
  · rintro ⟨x, hx, _, block⟩
    refine ⟨available.filter (fun i => test i x), fun _ h => (List.mem_filter.mp h).1,
      sufficient.mpr ⟨⟨x, hx, fun _ h => (List.mem_filter.mp h).2⟩, ?_⟩⟩
    intro y hy bad
    obtain ⟨i, mem, pass, fail⟩ := block y hy bad
    exact ⟨i, List.mem_filter.mpr ⟨mem, pass⟩, fail⟩

/-- For a finite current domain, an inclusion-minimal sufficient family
    has a rival for each member that passes every other selected test.
    A smaller family elsewhere in the search space may also suffice. -/
theorem irredundant [DecidableEq I] (inputs : List X)
    (h : Unique (restrict (fun x => x ∈ inputs) test ids) read answer) :
    (∀ small : List I, small ⊆ ids →
      Unique (restrict (fun x => x ∈ inputs) test small) read answer → ids ⊆ small) ↔
    ∀ i ∈ ids, ∃ y ∈ inputs, read y ≠ answer ∧ ∀ j ∈ ids, j ≠ i → test j y = true := by
  constructor
  · intro minimal i mem
    by_cases rival : ∃ y ∈ inputs, read y ≠ answer ∧ ∀ j ∈ ids, j ≠ i → test j y = true
    · exact rival
    let smaller := ids.filter (fun j => decide (j ≠ i))
    have sub : smaller ⊆ ids := fun _ hj => (List.mem_filter.mp hj).1
    have ok : Unique (restrict (fun x => x ∈ inputs) test smaller) read answer := by
      obtain ⟨x, hx, valid⟩ := h.1
      apply exclusion ⟨x, hx, fun j hj => valid j (sub hj)⟩
      rintro ⟨y, ⟨hy, all⟩, bad⟩
      exact rival ⟨y, hy, bad, fun j hj ne =>
        all j (List.mem_filter.mpr ⟨hj, decide_eq_true ne⟩)⟩
    have kept := (List.mem_filter.mp (minimal smaller sub ok mem)).2
    exact False.elim ((of_decide_eq_true kept) rfl)
  · intro rivals small sub ok i mem
    obtain ⟨y, hy, bad, pass⟩ := rivals i mem
    obtain ⟨j, hj, fail⟩ := (sufficient.mp ok).2 y hy bad
    by_cases eq : j = i
    · exact eq ▸ hj
    exact False.elim (Bool.false_ne_true (fail.symm.trans (pass j (sub hj) eq)))

end Entalith.Projection.Premises
