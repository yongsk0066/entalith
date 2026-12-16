import language.CodebookGoal
import language.Ground
import audit.Assemble

namespace Entalith.Language.Book
open Lean Audit Codebook

private def tableExpr (t : Table) : Expr :=
  mkApp5 (mkConst ``Table.mk) (mkRawNatLit t.epoch) (mkRawNatLit t.width)
    (Terms.masks t.mapping) (Terms.masks t.codes) (Terms.masks t.records)

private def queryExpr (q : Query) : Expr :=
  let answer := match q.answer with
    | none => mkApp (mkConst ``Option.none [.zero]) (mkConst ``Nat)
    | some x => mkApp2 (mkConst ``Option.some [.zero]) (mkConst ``Nat) (mkRawNatLit x)
  mkApp4 (mkConst ``Query.mk) (mkRawNatLit q.mask) (mkRawNatLit q.retained)
    (mkRawNatLit q.project) answer

def premise (t : Table) : Judgment :=
  ⟨s!"Conforms at {t.epoch}, width {t.width}", mkApp (mkConst ``Conforms) (tableExpr t)⟩

def goal (target : Expectation) : Judgment :=
  let q := target.query
  let title := match q.answer with
    | some n => s!"Unique {n}"
    | none => "Conflict"
  ⟨s!"{title} under {q.project} at {target.table.epoch}",
    mkApp2 (mkConst ``Contract) (tableExpr target.table) (queryExpr q)⟩

def certificate (t : Table) (line : Nat) : Application :=
  let data := tableExpr t
  { name := ``certify
    premises := []
    conclusion := premise t
    build := fun _ => mkApp2 (mkConst ``certify) data Terms.reflTrue
    cost := 3
    conditions := #[⟨line, "a mapped byte or codeword differs from the recorded return",
      mkApp (mkConst ``consistent) data, .denied⟩] }

def decideReading (target : Expectation) (line first : Nat) (other : Option Nat) : Application :=
  let args := #[tableExpr target.table, queryExpr target.query, mkRawNatLit first]
  let (name, test, why, inputs) := match other with
    | none => (``recover, ``fixed, "incompatible witness or reading fails on a compatible input", args)
    | some i => (``refute, ``differs, "expected two compatible inputs with different readings",
                 args.push (mkRawNatLit i))
  { name
    premises := [("encoding", premise target.table)]
    conclusion := goal target
    build := fun prior => mkApp2 (mkAppN (mkConst name) inputs) prior[0]! Terms.reflTrue
    cost := inputs.size + 3
    conditions := #[⟨line, why, mkAppN (mkConst test) inputs, .denied⟩] }

end Entalith.Language.Book
