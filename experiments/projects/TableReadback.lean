import language.CodebookTerms
import experiments.projects.Ground

/- A second interpreter of the actual proposition syntax. No labels or
   serialized goal fields are used to recover the table or the query. -/
namespace TableReadback
open Lean Entalith.Language Entalith.Codebook Readback

private def table : Expr → Option Table
  | .app (.app (.app (.app (.app (.const n []) e) w) m) c) r => do
    guard (n = ``Table.mk)
    return ⟨← number e, ← number w, ← rows m, ← rows c, ← rows r⟩
  | _ => none

private def answer : Expr → Option (Option Nat)
  | .app (.const k [.zero]) (.const t []) => do
    guard (k = ``Option.none ∧ t = ``Nat)
    return none
  | .app (.app (.const k [.zero]) (.const t [])) x => do
    guard (k = ``Option.some ∧ t = ``Nat)
    return some (← number x)
  | _ => none

private def query : Expr → Option Query
  | .app (.app (.app (.app (.const n []) m) r) p) a => do
    guard (n = ``Query.mk)
    return ⟨← number m, ← number r, ← number p, ← answer a⟩
  | _ => none

def provider : Expr → Option Table
  | .app (.const k []) arg => do
    guard (k = ``Conforms)
    table arg
  | _ => none

def reader : Expr → Option Expectation
  | .app (.app (.const k []) t) q => do
    guard (k = ``Entalith.Codebook.Contract)
    return ⟨← table t, ← query q⟩
  | _ => none

-- These shapes fix the field order independently of the private term builder.
private def layout (t : Table) : Expr :=
  .app (.app (.app (.app (.app (.const ``Table.mk []) (mkRawNatLit t.epoch))
    (mkRawNatLit t.width)) (Terms.masks t.mapping)) (Terms.masks t.codes)) (Terms.masks t.records)

private def question (q : Query) : Expr :=
  let arg := match q.answer with
    | none => Expr.app (.const ``Option.none [.zero]) (.const ``Nat [])
    | some x => Expr.app (.app (.const ``Option.some [.zero]) (.const ``Nat [])) (mkRawNatLit x)
  .app (.app (.app (.app (.const ``Query.mk []) (mkRawNatLit q.mask))
    (mkRawNatLit q.retained)) (mkRawNatLit q.project)) arg

private theorem layout_round (t : Table) : table (layout t) = some t := by
  unfold layout
  rw [table, mask, mask, mask]
  simp [guard, number]

private theorem question_round (q : Query) : query (question q) = some q := by
  obtain ⟨m, r, p, a⟩ := q
  cases a <;> rfl

theorem provider_round (t : Table) : provider (Book.premise t).type = some t := by
  change provider (.app (.const ``Conforms []) (layout t)) = _
  rw [provider, layout_round]
  simp [guard]

theorem reader_round (g : Expectation) : reader (Book.goal g).type = some g := by
  change reader (.app (.app (.const ``Entalith.Codebook.Contract []) (layout g.table))
    (question g.query)) = _
  rw [reader, layout_round, question_round]
  simp [guard]

theorem reading_round (g : Expectation) (line first : Nat) (other : Option Nat) :
    reader (Book.decideReading g line first other).conclusion.type = some g := by
  cases other <;> exact reader_round g

theorem reader_injective {a b : Expectation} (h : (Book.goal a).type = (Book.goal b).type) :
    a = b := by
  have same := congrArg reader h
  rwa [reader_round, reader_round, Option.some.injEq] at same

/-- The provider's actual conclusion matches what a reader requests exactly
    when every field, including the epoch and unused entries, agrees. -/
theorem edge_iff (t : Table) (g : Expectation) (provide consume first : Nat) (other : Option Nat) :
    [(Book.certificate t provide).conclusion.type] =
      (Book.decideReading g consume first other).premises.map (fun p => p.2.type) ↔
    t = g.table := by
  have needed : (Book.decideReading g consume first other).premises.map (fun p => p.2.type) =
      [(Book.premise g.table).type] := by cases other <;> rfl
  rw [needed]
  change [(Book.premise t).type] = [(Book.premise g.table).type] ↔ _
  constructor
  · intro h
    have same := congrArg provider (List.cons.inj h).1
    rwa [provider_round, provider_round, Option.some.injEq] at same
  · intro h
    rw [h]

end TableReadback
