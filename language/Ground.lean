import Lean.Expr

/- Ground argument constructors shared by reviewed profiles. -/
namespace Entalith.Language.Terms
open Lean

def list (type : Name) (xs : List Expr) : Expr :=
  let α := mkConst type
  xs.foldr (fun x rest => mkApp3 (mkConst ``List.cons [.zero]) α x rest)
    (mkApp (mkConst ``List.nil [.zero]) α)

def masks (xs : List Nat) := list ``Nat (xs.map mkRawNatLit)

def reflTrue := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) (mkConst ``Bool.true)

end Entalith.Language.Terms
