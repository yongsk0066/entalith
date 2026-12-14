import audit.Assemble
import audit.Kernel

open Lean Entalith.Audit

structure Request where
  review : Challenge
  plan : String
  artifact : Option (List Nat) := none
  deriving FromJson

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

-- A generic theorem need not mention its actual data arguments. Collect the
-- term constants as well as independent closed laws and the reviewer's goal.
def proofRoots (assembly : Assembly) (goal : Name) : Array Name := Id.run do
  let mut roots := (assembly.steps.map Proof.rule).push goal
  for step in assembly.steps do
    roots := (roots.push step.conclusion) ++ step.term.getUsedConstants
  return roots

def checkRequest (env : Environment) (request : Request) : IO Json := do
  let review := request.review
  let result := do
    let plan ← parse review.target request.plan
    let assembly := assemble env review plan
    let statement ← collect env #[review.goal.toName]
    let roots := proofRoots assembly review.goal.toName
    let deps ← collect env roots
    return (assembly, statement, roots, deps)
  match result with
  | .error issue => return issueReport issue
  | .ok (assembly, statement, roots, deps) =>
    let axioms := axiomNames deps
    let forbidden := forbiddenAxioms deps
    let imports := assembly.steps.filterMap fun step =>
      step.binding.map fun binding =>
        Json.mkObj [("rule", toJson step.rule.toString), ("binding", toJson binding)]
    let details := [
      ("imports", Json.arr imports),
      ("statement", names statement), ("dependencies", names deps),
      ("axioms", toJson (axioms.map Name.toString)),
      ("used", toJson (assembly.steps.map (fun p : Proof => p.rule.toString)))]
    if let some first := forbidden[0]? then
      let path := (explainAxiom deps roots first).map Name.toString
      return Json.mkObj (("code", toJson 1) :: ("path", toJson path) ::
        ("reason", toJson s!"unapproved axioms: {forbidden}") :: details)
    let kernel ← replayClosure deps
    if let some bytes := request.artifact then
      let some name := review.image |
        return issueReport ⟨.invalid, 0, "challenge has no image"⟩ details
      unless statement.contains name.toName && matchesImage kernel name.toName bytes do
        return issueReport ⟨.denied, 0, s!"artifact differs from reviewed {name}"⟩ details
    for step in assembly.steps do
      checkAt kernel step.conclusion step.term
    if let .ok term := assembly.root then
      checkAt kernel review.goal.toName term
    let details := if request.artifact.isSome then
        ("matched_image", toJson review.image) :: details else details
    let checked := ("checked", toJson (assembly.steps.map (fun p : Proof => p.conclusion.toString))) :: details
    match assembly.root with
    | .error issue => return issueReport issue checked
    | .ok _ => return Json.mkObj (("code", toJson 0) :: checked)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected one review request file")
  let data ← IO.FS.readFile path
  let requests : List Request ← IO.ofExcept (Json.parse data >>= fromJson?)
  initSearchPath (← findSysroot)
  let modules := (requests.map (·.review.moduleName.toName)).eraseDups
  let env ← importModules (modules.toArray.map (fun n => { module := n })) {}
  for request in requests do
    IO.println (← checkRequest env request).compress
