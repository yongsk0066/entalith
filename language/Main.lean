import language.Report

open Lean Entalith.Audit Entalith.Language

private def runPlan (env : Environment) (req : Request) (statement : Closure) : IO Json := do
  match parseDocument req.plan with
  | .error e => return diagnostic e
  | .ok doc =>
    let report ← match elaborate env req doc with
      | .error e => pure (diagnostic e (some doc))
      | .ok proof => do
        let checked ← replay env req.goal statement proof.assembly req.typesOnly
        pure (annotate env req proof checked)
    return (report.setObjVal! "module" (toJson doc.name)).setObjVal!
      "contract" (toJson doc.contract.words[1]?)

private def checkRequest (env : Environment) (req : Request) : IO Json := do
  let image := req.review.image
  let report ← match ← statementFor env req.goal image req.artifact with
    | .error issue => pure (issueReport issue)
    | .ok statement => do
      let r ← runPlan env req statement
      pure (withImage r image req.artifact)
  return report.setObjVal! "goal" (toJson req.goal.label)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List Request ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  -- Only the trusted driver controls these fields. The .ent import line
  -- is interpreted later and cannot change the loaded environment.
  let modules := (requests.map (·.review.moduleName.toName)).eraseDups
  let env ← importModules (modules.toArray.map (fun n => { module := n })) {}
  for req in requests do
    -- Bind each answer to the value actually decoded, including on error.
    let report ← checkRequest env req
    IO.println (Json.mkObj [("input", toJson req), ("report", report)]).compress
