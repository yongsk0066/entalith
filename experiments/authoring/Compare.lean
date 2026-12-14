import language.Elaborate
import audit.Replay

/- Test harness for the fixed direct Lean fixtures only. The production
   checker never loads a module supplied with a contract or a bundle. -/
open Lean Entalith.Audit Entalith.Language

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected independent goal file")
  let request : Request ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Study }] {}
  let goal := request.goal
  let .ok statement ← statementFor env goal none none |
    throw (IO.userError "missing study goal")
  let step : Step := ⟨1, "direct", "result", []⟩
  let application : Application := {
    name := `Study.result, premises := [], conclusion := goal,
    build := fun _ => mkConst `Study.result, cost := 1 }
  let theory := assemble goal (fun _ => .ok application) ⟨#[step], "direct", 1⟩
  -- The kernel checks the actual direct theorem at the independent type.
  -- Changing its annotation to a weaker proposition must fail here.
  let result ← replay env goal statement theory
  IO.println result.compress
