import audit.Assemble
import audit.Kernel

namespace Entalith.Audit
open Lean

def issueReport (issue : Issue) (extra : List (String × Json) := []) : Json :=
  let code := match issue.kind with
    | .invalid => 3
    | .pending => 2
    | .denied => 1
  Json.mkObj ([("code", toJson code), ("line", toJson issue.line), ("reason", toJson issue.detail)] ++ extra)

def names (deps : Closure) : Json :=
  toJson ((deps.keysArray.qsort Name.lt).map Name.toString)

private def collect (env : Environment) (roots : Array Name) : Result Closure :=
  (dependencies env roots).mapError fun
    | .missing n => ⟨.invalid, 0, s!"missing dependency {n}"⟩
    | .unsupported n => ⟨.denied, 0, s!"unsupported dependency {n}"⟩

-- A generic theorem need not mention its actual arguments. Include every
-- intermediate type and term, including data with embedded proof fields.
private def proofRoots (assembly : Assembly) (goal : Judgment) : Array Name := Id.run do
  let mut roots := (assembly.steps.map (·.app.name)) ++ goal.type.getUsedConstants
  for step in assembly.steps do
    roots := roots ++ step.app.conclusion.type.getUsedConstants ++ step.term.getUsedConstants
    for condition in step.app.conditions do
      roots := roots ++ condition.test.getUsedConstants
  return roots

/-- File identity depends only on the statement. Check it in its own kernel
    before the candidate can submit a rule or leave a premise open. -/
def statementFor (env : Environment) (goal : Judgment) (image : Option String)
    (artifact : Option (List Nat)) : IO (Result Closure) := do
  let checked := collect env goal.type.getUsedConstants
  let .ok statement := checked | return checked
  if let some bytes := artifact then
    let some name := image |
      return .error ⟨.invalid, 0, "challenge has no image"⟩
    let forbidden := forbiddenAxioms statement
    unless forbidden.isEmpty do
      return .error ⟨.denied, 0, s!"unapproved statement axioms: {forbidden}"⟩
    let kernel ← replayClosure statement
    unless statement.contains name.toName && matchesImage kernel name.toName bytes do
      return .error ⟨.denied, 0, s!"artifact differs from reviewed {name}"⟩
  return .ok statement

def withImage (report : Json) (name : Option String) (bytes : Option (List Nat)) : Json :=
  if let (some image, some _) := (name, bytes) then
    report.setObjVal! "matched_image" (toJson image)
  else report

private def requireProp (kernel : Kernel.Environment) (goal : Judgment) : IO Unit := do
  let .ok (.sort .zero) := Kernel.check (Environment.ofKernelEnv kernel) {} goal.type |
    throw (IO.userError s!"ill-formed proposition {goal.label}")

/-- The same replay path checks reviewed applications and data-specialized
    applications. Checking types alone cannot produce an accepted proof. -/
def replay (env : Environment) (goal : Judgment) (statement : Closure)
    (assembly : Assembly) (typesOnly : Bool := false) : IO Json := do
  let roots := proofRoots assembly goal
  match collect env roots with
  | .error issue => return issueReport issue
  | .ok deps =>
    let axioms := axiomNames deps
    let forbidden := forbiddenAxioms deps
    let imports := assembly.steps.filterMap fun step =>
      step.app.binding.map fun binding =>
        Json.mkObj [("rule", toJson step.app.name.toString), ("binding", toJson binding)]
    let details := [
      ("imports", Json.arr imports),
      ("statement", names statement), ("dependencies", names deps),
      ("axioms", toJson (axioms.map Name.toString)),
      ("used", toJson (assembly.steps.map (·.app.name.toString)))]
    if let some first := forbidden[0]? then
      let path := (explainAxiom deps roots first).map Name.toString
      return Json.mkObj (("code", toJson 1) :: ("path", toJson path) ::
        ("reason", toJson s!"unapproved axioms: {forbidden}") :: details)
    let kernel ← replayClosure deps
    requireProp kernel goal
    let key := if typesOnly then "typed" else "checked"
    let mut done : Array String := #[]
    for step in assembly.steps do
      requireProp kernel step.app.conclusion
      if !typesOnly then
        for condition in step.app.conditions do
          let .ok valid := Kernel.isDefEq (Environment.ofKernelEnv kernel) {} condition.test (mkConst `Bool.true) |
            throw (IO.userError "failed to check a Boolean obligation")
          unless valid do
            return issueReport ⟨condition.failure, condition.line, condition.detail⟩
              ((key, toJson done) :: details)
        checkTerm kernel step.app.conclusion.type step.term
      done := done.push step.app.conclusion.label
    let checked := (key, toJson done) :: details
    match assembly.root with
    | .error issue => return issueReport issue checked
    | .ok term =>
      if !typesOnly then checkTerm kernel goal.type term
      return Json.mkObj (("code", toJson 0) :: checked)

end Entalith.Audit
