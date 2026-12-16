import language.Ground

/- Shared test decoders for ground expressions, independent of any profile. -/
namespace Readback
open Lean Entalith.Language

def vector {α : Type} (ty : Name) (read : Expr → Option α) : Expr → Option (List α)
  | .app (.const n [.zero]) (.const t []) =>
    if n = ``List.nil ∧ t = ty then some [] else none
  | .app (.app (.app (.const n [.zero]) (.const t [])) x) xs => do
    guard (n = ``List.cons ∧ t = ty)
    return (← read x) :: (← vector ty read xs)
  | _ => none

def number : Expr → Option Nat
  | .lit (.natVal n) => some n
  | _ => none

def rows := vector ``Nat number

theorem series {α : Type} (ty : Name) (read : Expr → Option α) (write : α → Expr)
    (round : ∀ a, read (write a) = some a) (xs : List α) :
    vector ty read (Terms.list ty (xs.map write)) = some xs := by
  induction xs with
  | nil => simp [Terms.list, mkApp, mkConst, vector]
  | cons x xs ih =>
    change vector ty read (.app (.app (.app (.const ``List.cons [.zero]) (.const ty []))
      (write x)) (Terms.list ty (xs.map write))) = _
    rw [vector, round x, ih]
    simp [guard]

theorem mask (xs : List Nat) : rows (Terms.masks xs) = some xs :=
  series ``Nat number mkRawNatLit (fun _ => rfl) xs

end Readback
