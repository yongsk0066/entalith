import audit.Resolve

namespace Entalith.Audit
open Lean

structure Proof where
  conclusion : Name
  term : Expr
  size : Nat
  rule : Name
  binding : Option Binding

private def applyRule (env : Environment) (review : Challenge)
    (prior : List (String × Proof)) (step : Step) : Result Proof := do
  let sig ← resolve env review step
  let mut term := sig.term
  let mut pending := sig.premises
  let mut size := 1 + sig.term.getAppNumArgs
  for arg in step.args do
    let some premise := prior.lookup arg |
      throw ⟨.invalid, step.line, s!"unresolved reference {arg}"⟩
    let (binder, expected) :: rest := pending |
      throw ⟨.invalid, step.line, s!"{step.rule} has no premise for {arg}"⟩
    if expected != premise.conclusion then
      throw ⟨.denied, step.line,
        s!"{step.rule}.{binder} requires {expected}, {arg} proves {premise.conclusion}"⟩
    size := size + premise.size
    pending := rest
    term := mkApp term premise.term
  if size > 1024 then throw ⟨.invalid, step.line, "expanded proof exceeds 1024 applications"⟩
  if let (binder, expected) :: _ := pending then
    throw ⟨.pending, step.line, s!"{step.rule}.{binder} requires {expected}"⟩
  return ⟨sig.conclusion, term, size, sig.name, sig.binding⟩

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
