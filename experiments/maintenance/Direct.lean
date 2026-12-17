import language.ObservationGoal
import language.Terms
import audit.Replay

/- Only for reviewed study sources. The selected question enters independently. -/
open Lean Entalith.Audit Entalith.Language

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected a raw observation goal")
  let (canonical, selected) ← IO.ofExcept (RawGoal.read (← IO.FS.readBinFile file))
  let goal := Terms.goal selected
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Study }] {}
  let .ok statement ← statementFor env goal none none |
    throw (IO.userError "missing statement")
  let step : Step := ⟨1, "direct", "result", []⟩
  let app : Application := {
    name := `Study.result, premises := [], conclusion := goal,
    build := fun _ => mkConst `Study.result, cost := 1 }
  let proof := assemble goal (fun _ => .ok app) ⟨#[step], "direct", 1⟩
  let report ← try replay env goal statement proof
    catch err => pure (Json.mkObj [("code", toJson 1), ("reason", toJson err.toString)])
  IO.println (report.setObjVal! "question" (toJson canonical)).compress
