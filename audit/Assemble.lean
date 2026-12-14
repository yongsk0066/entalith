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

private def applyRule (prior : List (String × Proof)) (step : Step)
    (rule : Application) : Result Proof := do
  let mut terms := #[]
  let mut pending := rule.premises
  let mut size := rule.cost
  for arg in step.args do
    let some premise := prior.lookup arg |
      throw ⟨.invalid, step.line, s!"unresolved reference {arg}"⟩
    let (binder, expected) :: rest := pending |
      throw ⟨.invalid, step.line, s!"{step.rule} has no premise for {arg}"⟩
    let actual := premise.app.conclusion
    if expected.type != actual.type then
      throw ⟨.denied, step.line,
        s!"{step.rule}.{binder} requires {expected.label}, {arg} proves {actual.label}"⟩
    size := size + premise.size
    pending := rest
    terms := terms.push premise.term
  if size > 1024 then throw ⟨.invalid, step.line, "expanded proof exceeds 1024 applications"⟩
  if let (binder, expected) :: _ := pending then
    throw ⟨.pending, step.line, s!"{step.rule}.{binder} requires {expected.label}"⟩
  return ⟨step, rule, rule.build terms, size⟩

structure Assembly where
  steps : Array Proof
  root : Result Expr

/-- The backend does not know the surface syntax. Every elaborator must
    supply typed nodes and an independently selected root. -/
def assemble (goal : Judgment) (elaborate : Step → Result Application)
    (plan : Plan) : Assembly := Id.run do
  let mut prior := []
  let mut proofs := #[]
  for step in plan.steps do
    match (elaborate step).bind (applyRule prior step) with
    | .error issue => return ⟨proofs, .error issue⟩
    | .ok proof =>
      prior := (step.label, proof) :: prior
      proofs := proofs.push proof
  let some root := prior.lookup plan.conclusion |
    return ⟨proofs, .error ⟨.invalid, plan.line, "unknown conclusion"⟩⟩
  let actual := root.app.conclusion
  if actual.type != goal.type then
    let detail := s!"expected {goal.label}, received {actual.label}"
    return ⟨proofs, .error ⟨.denied, plan.line, detail⟩⟩
  return ⟨proofs, .ok root.term⟩

end Entalith.Audit
