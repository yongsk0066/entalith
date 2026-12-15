import language.Terms

/- A left inverse to the observation translation. Inspect the actual expression
   constructors, including list order, universes and all numeric arguments.
   Neither display names nor the JSON printed by the frontend enter the proof. -/
namespace Readback
open Lean Entalith.Language Entalith.Observation

private def vector {α : Type} (ty : Name) (read : Expr → Option α) : Expr → Option (List α)
  | .app (.const n [.zero]) (.const t []) =>
    if n = ``List.nil ∧ t = ty then some [] else none
  | .app (.app (.app (.const n [.zero]) (.const t [])) x) xs => do
    guard (n = ``List.cons ∧ t = ty)
    return (← read x) :: (← vector ty read xs)
  | _ => none

private def number : Expr → Option Nat
  | .lit (.natVal n) => some n
  | _ => none

private def rows := vector ``Nat number

private def projection : Expr → Option Entalith.Observation.Map
  | .app (.app (.const n []) a) b => do
    guard (n = ``Entalith.Observation.Map.mk)
    return ⟨← rows a, ← number b⟩
  | _ => none

private def source : Expr → Option Entalith.Observation.Source
  | .app (.app (.app (.app (.app (.app (.const n []) e) i) w) a) b) p => do
    guard (n = ``Entalith.Observation.Source.mk)
    return ⟨← number e, ← number i, ← number w, ← rows a, ← number b, ← projection p⟩
  | _ => none

private def path : Expr → Option Branch
  | .app (.app (.const n []) s) v => do
    guard (n = ``Branch.mk)
    return ⟨← source s, ← projection v⟩
  | _ => none

def contract : Expr → Option Expectation
  | .app (.app (.app (.app (.const n []) e) w) a) bs => do
    guard (n = ``Entalith.Observation.Contract)
    return ⟨← number e, ← number w, ← number a, ← vector ``Branch path bs⟩
  | _ => none

def raw : Expr → Option (Entalith.Observation.Source × Nat)
  | .app (.app (.const n []) s) v => do
    guard (n = ``Entalith.Observation.Raw)
    return (← source s, ← number v)
  | _ => none

private theorem series {α : Type} (ty : Name) (read : Expr → Option α) (write : α → Expr)
    (round : ∀ a, read (write a) = some a) (xs : List α) :
    vector ty read (Terms.list ty (xs.map write)) = some xs := by
  induction xs with
  | nil => simp [Terms.list, mkApp, mkConst, vector]
  | cons x xs ih =>
    change vector ty read (.app (.app (.app (.const ``List.cons [.zero]) (.const ty []))
      (write x)) (Terms.list ty (xs.map write))) = _
    rw [vector, round x, ih]
    simp [guard]

private theorem mask (xs : List Nat) : rows (Terms.masks xs) = some xs :=
  series ``Nat number mkRawNatLit (fun _ => rfl) xs

-- Independent spelling of the expected shape. Definitional equality with
-- the actual private constructors is checked at the two public interfaces.
private def shape (m : Entalith.Observation.Map) : Expr :=
  .app (.app (.const ``Entalith.Observation.Map.mk []) (Terms.masks m.rows)) (mkRawNatLit m.offset)

private def system (s : Entalith.Observation.Source) : Expr :=
  .app (.app (.app (.app (.app (.app (.const ``Entalith.Observation.Source.mk [])
    (mkRawNatLit s.epoch)) (mkRawNatLit s.branch)) (mkRawNatLit s.inputs))
    (Terms.masks s.equations)) (mkRawNatLit s.rhs)) (shape s.project)

private def route (b : Branch) : Expr :=
  .app (.app (.const ``Branch.mk []) (system b.source)) (shape b.view)

private theorem map_round (m : Entalith.Observation.Map) : projection (shape m) = some m := by
  unfold shape
  rw [projection, mask]
  simp [guard, number]

private theorem source_round (s : Entalith.Observation.Source) : source (system s) = some s := by
  unfold system
  rw [source, mask, map_round]
  simp [guard, number]

private theorem branch_round (b : Branch) : path (route b) = some b := by
  unfold route
  rw [path, source_round, map_round]
  simp [guard]

theorem contract_round (g : Expectation) : contract (Terms.goal g).type = some g := by
  change contract (.app (.app (.app (.app (.const ``Entalith.Observation.Contract [])
    (mkRawNatLit g.epoch)) (mkRawNatLit g.width)) (mkRawNatLit g.answer))
    (Terms.list ``Branch (g.branches.map route))) = _
  rw [contract, series ``Branch path route branch_round]
  simp [guard, number]

theorem raw_round (c : Certificate) (value : Nat) :
    raw (Terms.raw c value).type = some (c.subject.branch.source, value) := by
  change raw (.app (.app (.const ``Entalith.Observation.Raw [])
    (system c.subject.branch.source)) (mkRawNatLit value)) = _
  rw [raw, source_round]
  simp [guard, number]

theorem projection_round (line : Nat) (label name : String) (s : Entalith.Observation.Source)
    (value : Nat) (w : Witness) :
    raw (Terms.projection line label name s value w).conclusion.type = some (s, value) := by
  change raw (.app (.app (.const ``Entalith.Observation.Raw [])
    (system s)) (mkRawNatLit value)) = _
  rw [raw, source_round]
  simp [guard, number]

theorem contract_injective {a b : Expectation} (h : (Terms.goal a).type = (Terms.goal b).type) :
    a = b := by
  have same := congrArg contract h
  rwa [contract_round, contract_round, Option.some.injEq] at same

theorem raw_injective {a b : Certificate} {x y : Nat}
    (h : (Terms.raw a x).type = (Terms.raw b y).type) :
    a.subject.branch.source = b.subject.branch.source ∧ x = y := by
  have same := congrArg raw h
  rwa [raw_round, raw_round, Option.some.injEq, Prod.mk.injEq] at same

/-- An inferred export and a request have identical proposition syntax exactly
    when all source fields and the projected value match. Neither the chosen
    witness nor the provider's spelling enters that criterion. -/
theorem edge_iff (line : Nat) (label name : String) (s : Entalith.Observation.Source)
    (x : Nat) (w : Witness) (c : Certificate) (y : Nat) :
    (Terms.projection line label name s x w).conclusion.type = (Terms.raw c y).type ↔
    s = c.subject.branch.source ∧ x = y := by
  constructor
  · intro h
    have same := congrArg raw h
    rwa [projection_round, raw_round, Option.some.injEq, Prod.mk.injEq] at same
  · rintro ⟨rfl, rfl⟩
    rfl

end Readback
