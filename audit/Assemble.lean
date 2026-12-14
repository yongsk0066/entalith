import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson
import Lean.Environment
import audit.Plan

namespace Entalith.Audit
open Lean

/-- The reviewer provides a closed target and the only names available to a plan.
    The candidate provides neither module names nor Lean terms. -/
structure Challenge where
  target : String
  goal : String
  moduleName : String
  rules : List (String × String)
  image : Option String := none
  deriving FromJson

structure Proof where
  conclusion : Name
  term : Expr
  size : Nat
  rule : Name

private def namedProp (env : Environment) (type : Expr) : Option Name := do
  let .const name [] := type | none
  let some (.defnInfo info) := env.find? name | none
  guard (info.type == .sort .zero && info.levelParams.isEmpty)
  return name

-- Only monomorphic, non-dependent arrows between named propositions cross this
-- boundary. Bindings inside a reviewed theorem may use the full Lean logic.
private def applyRule (env : Environment) (review : Challenge)
    (prior : List (String × Proof)) (step : Step) : Result Proof := do
  let some decl := review.rules.lookup step.rule |
    throw ⟨.denied, step.line, s!"unregistered rule {step.rule}"⟩
  let name := decl.toName
  let some (.thmInfo thm) := env.find? name |
    throw ⟨.denied, step.line, s!"{name} is not a theorem"⟩
  unless thm.levelParams.isEmpty do
    throw ⟨.invalid, step.line, s!"{name} needs a closed specialization"⟩
  let mut term := mkConst name
  let mut ty := thm.type
  let mut size := 1
  for arg in step.args do
    let some premise := prior.lookup arg |
      throw ⟨.invalid, step.line, s!"unresolved reference {arg}"⟩
    let .forallE binder dom body _ := ty |
      throw ⟨.invalid, step.line, s!"{step.rule} has no premise for {arg}"⟩
    let some expected := namedProp env dom |
      throw ⟨.invalid, step.line, s!"{name} needs a named premise for {binder}"⟩
    if expected != premise.conclusion then
      throw ⟨.denied, step.line,
        s!"{step.rule}.{binder} requires {expected}, {arg} proves {premise.conclusion}"⟩
    if body.hasLooseBVars then throw ⟨.invalid, step.line, s!"dependent rule {name}"⟩
    size := size + premise.size
    if size > 1024 then throw ⟨.invalid, step.line, "expanded proof exceeds 1024 applications"⟩
    ty := body
    term := mkApp term premise.term
  if let .forallE binder dom _ _ := ty then
    let expected := (namedProp env dom).getD .anonymous
    throw ⟨.pending, step.line, s!"{step.rule}.{binder} requires {expected}"⟩
  let some result := namedProp env ty |
    throw ⟨.invalid, step.line, s!"{name} needs a named conclusion"⟩
  return ⟨result, term, size, name⟩

structure Assembly where
  steps : Array Proof
  root : Result Expr

/-- Keep the well-typed prefix when the next obligation is missing. It must
    still pass the policy and kernel checks before being reported as checked. -/
def assemble (env : Environment) (review : Challenge) (plan : Plan) : Assembly := Id.run do
  let mut prior := []
  let mut proofs := #[]
  for step in plan.steps do
    match applyRule env review prior step with
    | .error issue => return ⟨proofs, .error issue⟩
    | .ok proof =>
      prior := (step.label, proof) :: prior
      proofs := proofs.push proof
  let some root := prior.lookup plan.conclusion |
    return ⟨proofs, .error ⟨.invalid, plan.line, "unknown conclusion"⟩⟩
  if root.conclusion != review.goal.toName then
    let detail := s!"expected {review.goal}, received {root.conclusion}"
    return ⟨proofs, .error ⟨.denied, plan.line, detail⟩⟩
  return ⟨proofs, .ok root.term⟩

end Entalith.Audit
