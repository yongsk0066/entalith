import audit.Resolve

namespace Entalith.Audit
open Lean

/-- Only the expression identifies a judgment. The label is for readers.
    In particular, two differently stamped applications must not become
    interchangeable just because their computed outputs coincide. -/
structure Judgment where
  label : String
  type : Expr

def named (n : Name) : Judgment := ⟨n.toString, mkConst n⟩

/-- A side condition checked by kernel conversion when verifying a term.
    Passing this check alone never establishes the term's conclusion. -/
structure Condition where
  line : Nat
  detail : String
  test : Expr
  /-- An unforced conclusion is open. Either failure stops proof checking. -/
  failure : Kind

/-- A typed application supplied by a reviewed elaborator. The builder
    receives only the terms for the exact premises in declaration order. -/
structure Application where
  name : Name
  premises : List (String × Judgment)
  conclusion : Judgment
  build : Array Expr → Expr
  cost : Nat
  binding : Option Binding := none
  conditions : Array Condition := #[]

def registered (env : Environment) (review : Challenge) (step : Step) :
    Result Application := do
  let sig ← resolve env review step
  return {
    name := sig.name
    premises := sig.premises.map fun (slot, ty) => (slot.toString, named ty)
    conclusion := named sig.conclusion
    build := mkAppN sig.term
    cost := 1 + sig.term.getAppNumArgs
    binding := sig.binding
  }

structure Proof where
  step : Step
  app : Application
  term : Expr
  size : Nat

/-- Extra information for a source-level diagnostic. A missing slot and
    a mismatched argument need different repairs. Indices start at zero. -/
structure Obstacle where
  issue : Issue
  argument : Option Nat := none
  required : Option Judgment := none
  application : Option Application := none

private def applyRule (prior : List (String × Proof)) (step : Step)
    (rule : Application) : Except Obstacle Proof := do
  let mut terms := #[]
  let mut pending := rule.premises
  let mut size := rule.cost
  for arg in step.args do
    let some premise := prior.lookup arg |
      throw {issue := ⟨.invalid, step.line, s!"unresolved reference {arg}"⟩, argument := some terms.size}
    let (binder, expected) :: rest := pending |
      throw {issue := ⟨.invalid, step.line, s!"{step.rule} has no premise for {arg}"⟩, argument := some terms.size}
    let actual := premise.app.conclusion
    if expected.type != actual.type then
      throw {issue := ⟨.denied, step.line,
               s!"{step.rule}.{binder} requires {expected.label}, {arg} proves {actual.label}"⟩
             argument := some terms.size, required := some expected}
    size := size + premise.size
    pending := rest
    terms := terms.push premise.term
  if size > 1024 then throw {issue := ⟨.invalid, step.line, "expanded proof exceeds 1024 applications"⟩}
  if let (binder, expected) :: _ := pending then
    throw {issue := ⟨.pending, step.line, s!"{step.rule}.{binder} requires {expected.label}"⟩
           argument := some terms.size, required := some expected}
  return ⟨step, rule, rule.build terms, size⟩

structure Assembly where
  steps : Array Proof
  root : Result Expr
  obstacle : Option Obstacle

/-- The backend does not know the surface syntax. Every elaborator must
    supply typed nodes and an independently selected root. -/
def assemble (goal : Judgment) (elaborate : Step → Result Application)
    (plan : Plan) : Assembly := Id.run do
  let mut prior := []
  let mut proofs := #[]
  for step in plan.steps do
    let app := (elaborate step).mapError fun issue => ({ issue } : Obstacle)
    match app.bind (applyRule prior step) with
    | .error obstacle =>
      let blocked := {obstacle with application := app.toOption}
      return ⟨proofs, .error obstacle.issue, some blocked⟩
    | .ok proof =>
      prior := (step.label, proof) :: prior
      proofs := proofs.push proof
  let some root := prior.lookup plan.conclusion |
    return ⟨proofs, .error ⟨.invalid, plan.line, "unknown conclusion"⟩, none⟩
  let actual := root.app.conclusion
  if actual.type != goal.type then
    let detail := s!"expected {goal.label}, received {actual.label}"
    return ⟨proofs, .error ⟨.denied, plan.line, detail⟩, none⟩
  return ⟨proofs, .ok root.term, none⟩

/-- A nonempty set of independent steps can have one transactional root.
    The kernel sees the conjunction of their exact closed types and all
    the original terms. The first proposition needs no wrapper. -/
def together (label : String) (first second : String × Judgment)
    (rest : List (String × Judgment)) : Application :=
  let tail := second :: rest
  let combine := fun left right => mkApp2 (mkConst ``And) left right
  let target := tail.foldl (fun ty slot => combine ty slot.2.type) first.2.type
  { name := ``And.intro
    premises := first :: tail
    conclusion := ⟨label, target⟩
    cost := 4 * tail.length
    build := fun args => Id.run do
      let mut ty := first.2.type
      let mut term := args[0]!
      for ((_, next), proof) in tail.zip (args.toList.drop 1) do
        term := mkApp4 (mkConst ``And.intro) ty next.type term proof
        ty := combine ty next.type
      return term }

end Entalith.Audit
