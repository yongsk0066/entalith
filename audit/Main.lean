import audit.Replay

open Lean Entalith.Audit

structure Request where
  review : Challenge
  plan : String
  artifact : Option (List Nat) := none
  deriving FromJson, ToJson

def checkRequest (env : Environment) (request : Request) : IO Json := do
  let review := request.review
  let goal := named review.goal.toName
  match ← statementFor env goal review.image request.artifact with
  | .error issue => return issueReport issue
  | .ok statement =>
    let report ← match parse review.target request.plan with
      | .error issue => pure (issueReport issue)
      | .ok plan => replay env goal statement (assemble goal (registered env review) plan)
    return withImage report review.image request.artifact

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected one review request file")
  let data ← IO.FS.readFile path
  let requests : List Request ← IO.ofExcept (Json.parse data >>= fromJson?)
  initSearchPath (← findSysroot)
  let modules := (requests.map (·.review.moduleName.toName)).eraseDups
  let env ← importModules (modules.toArray.map (fun n => { module := n })) {}
  for request in requests do
    let report ← checkRequest env request
    IO.println (Json.mkObj [("input", toJson request), ("report", report)]).compress
