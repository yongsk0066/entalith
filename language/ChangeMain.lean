import language.Change

/- The two independent questions, if present, use the original observation
   reader. The bound proof contains no declarations or executable code. -/
open Lean Entalith.Audit Entalith.Language

private structure Input where
  plan : String
  kind : String
  current : String
  previous : Option String
  typesOnly : Bool
  deriving FromJson, ToJson

private def read (request : Input) : Except String (Change.Selection × Judgment × Json) := do
  let (canonical, current) ← RawGoal.read request.current.toUTF8
  let prior ← request.previous.mapM fun raw => RawGoal.read raw.toUTF8
  let s : Change.Selection := ⟨request.kind, current, prior.map Prod.snd⟩
  let texts := Json.mkObj [("current", toJson canonical), ("previous", toJson (prior.map Prod.fst))]
  return (s, ← Change.root s, texts)

private def check (env : Environment) (s : Change.Selection) (goal : Judgment) (req : Input) : IO Json := do
  let .ok statement ← statementFor env goal none none |
    throw (IO.userError "observation decision unavailable")
  let report ← match Change.prepare s goal req.plan with
    | .error issue => pure (issueReport issue)
    | .ok a => do
      let result ← replay env goal statement a req.typesOnly
      pure (result.setObjVal! "derivation" (Change.derivation a))
  let model := Json.mkObj [("target", toJson s)]
  return (report.setObjVal! "model" model).setObjVal! "goal" (toJson goal.label)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List Input ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := Change.library }] {}
  for req in requests do
    let fields := [("profile", Change.profile), ("input", toJson req)]
    match read req with
    | .error e => IO.println (Json.mkObj (("invalid", toJson e) :: fields)).compress
    | .ok (s, goal, canonical) =>
      let report ← check env s goal req
      IO.println (Json.mkObj ([("canonical", canonical), ("target", toJson s),
        ("report", report)] ++ fields)).compress
