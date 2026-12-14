import Lean.Util.CollectAxioms
import audit.Kernel

/- Check transitive axioms against Lean's own collection algorithm. Also
   exercise the final kernel boundary without invoking the plan assembler. -/
open Lean Entalith.Audit

def checkAxioms (env : Environment) (name : Name) : IO Unit := do
  let .ok deps := dependencies env #[name] |
    throw (IO.userError s!"missing dependencies at {name}")
  unless (`Adversarial).isPrefixOf name || (forbiddenAxioms deps).isEmpty do
    throw (IO.userError s!"unexpected dependency at {name}: {forbiddenAxioms deps}")
  let reference ← (collectAxioms name : CoreM (Array Name)).toIO'
    {fileName := "Boundary.lean", fileMap := default} {env}
  unless axiomNames deps == reference.qsort Name.lt do
    throw (IO.userError s!"axiom disagreement at {name}: {axiomNames deps} vs {reference}")

def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let (mods, decls) := args.span (· != "--roots")
  let env ← importModules (mods.toArray.map (fun s => {module := s.toName})) {}
  let roots := (decls.drop 1).map String.toName
  unless roots.contains `Adversarial.hidden && roots.contains `Reader.join do
    throw (IO.userError "missing control declarations")
  for name in roots do checkAxioms env name
  IO.println s!"axiom cross-check: {roots.length} declarations"

  let .ok deps := dependencies env #[`Reader.GlobalBytes, `Reader.left] |
    throw (IO.userError "missing test dependencies")
  let kernel ← replayClosure deps
  checkAt kernel `Reader.Left (mkConst `Reader.left)
  let rejected ← try
    checkAt kernel `Reader.GlobalBytes (mkConst `Reader.left)
    pure false
  catch ex =>
    IO.println s!"kernel rejection: {ex}"
    pure <| ex.toString.contains "declaration type mismatch" &&
      ex.toString.contains "Reader.Left" && ex.toString.contains "Reader.GlobalBytes"
  unless rejected do throw (IO.userError "expected a kernel type mismatch on the wrong root")
  let .ok holes := dependencies env #[`sorryAx] |
    throw (IO.userError "missing hole primitive")
  unless (forbiddenAxioms holes).contains `sorryAx do
    throw (IO.userError "policy missed proof hole")
  IO.println "hole rejected"
