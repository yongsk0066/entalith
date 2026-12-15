import language.ObservationGoal
import language.AffineReport

/- The reviewer supplies the goal bytes independently. No request field
   can select a module to import or a constant to use as the proposition. -/
open Lean Entalith.Audit Entalith.Language

private structure ObservationInput where
  plan : String
  raw : String
  typesOnly : Bool
  deriving FromJson, ToJson

private def check (env : Environment) (req : ObservationInput)
    (expected : Expectation) : IO Json := do
  let goal := Terms.goal expected
  let .ok statement ← statementFor env goal none none |
    throw (IO.userError "observation statement unavailable")
  match parseDocument req.plan with
  | .error e => return diagnostic e
  | .ok doc =>
    let report ← match prepareAffine doc expected with
      | .error e => pure (diagnostic e (some doc))
      | .ok p => do
        let checked ← replay env goal statement p.assembly req.typesOnly
        pure (p.annotate req.typesOnly checked)
    return (report.setObjVal! "module" (toJson doc.name)).setObjVal!
      "contract" (toJson doc.contract.words[1]?)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List ObservationInput ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := observationLibrary }] {}
  for req in requests do
    match RawGoal.read req.raw.toUTF8 with
    | .error e => IO.println (Json.mkObj [("profile", observationProfile), ("input", toJson req),
      ("invalid", toJson e)]).compress
    | .ok (canonical, target) =>
      let report ← check env req target
      IO.println (Json.mkObj [("profile", observationProfile), ("input", toJson req),
        ("canonical", toJson canonical),
        ("target", toJson target),
        ("report", report.setObjVal! "goal" (toJson (Terms.goal target).label))]).compress
