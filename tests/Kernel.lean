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

def checkRejectedDependencies (env : Environment) : IO Unit := do
  let op := `Adversarial.partialValue
  let impl := Compiler.mkUnsafeRecName op
  unless (env.find? op).any (fun ci => ci matches .opaqueInfo _) &&
      (env.find? impl).any ConstantInfo.isPartial do
    throw (IO.userError "review the toolchain's partial declaration representation")
  for name in [`Adversarial.unsafeValue, op, impl] do
    match dependencies env #[name] with
    | .error (.unsupported n) => unless n == name do
        throw (IO.userError s!"wrong unsupported dependency {n}")
    | _ => throw (IO.userError s!"expected an unsupported declaration at {name}")

  let .error (.unsupported n) := dependencies env #[`Adversarial.viaPartial] |
    throw (IO.userError "policy missed a transitive partial dependency")
  unless n == op do throw (IO.userError s!"wrong partial dependency {n}")

  let .ok opaqueDeps := dependencies env #[`Adversarial.throughOpaque] |
    throw (IO.userError "cannot inspect the opaque proof")
  unless forbiddenAxioms opaqueDeps == #[`Adversarial.retainedLaw] do
    throw (IO.userError "policy missed a law used through an opaque proof")

  let .ok nativeDeps := dependencies env #[`Adversarial.computed] |
    throw (IO.userError "cannot inspect the native proof")
  let blocked := forbiddenAxioms nativeDeps
  unless blocked.any (fun n => n.toString.contains "native_decide") do
    throw (IO.userError s!"policy missed native evaluation: {blocked}")
  IO.println s!"rejected unsafe, partial, opaque axiom and native evidence {blocked}"

private def expectReplayError (deps : Closure) (reason : String) : IO Unit := do
  let failure ← try
    let _ ← replayClosure deps
    pure ""
  catch ex => pure ex.toString
  unless failure.contains reason && failure.contains "Reader.left" do
    throw (IO.userError s!"expected {reason} at Reader.left, got {failure}")

-- Modify one entry at a time in the same in-memory closure. The initial
-- successful replay rules out a broken fixture as the reason for rejection.
def checkChangedClosure (env : Environment) : IO Unit := do
  let .ok deps := dependencies env #[`Reader.left, `Reader.right] |
    throw (IO.userError "missing branch controls")
  let some (.thmInfo left) := deps[`Reader.left]? |
    throw (IO.userError "missing left theorem")
  let some (.defnInfo lhs) := deps[`Reader.Left]? |
    throw (IO.userError "missing left proposition")
  let some (.defnInfo rhs) := deps[`Reader.Right]? |
    throw (IO.userError "missing right proposition")
  let _ ← replayClosure deps
  expectReplayError (deps.insert `Reader.left (.thmInfo {left with value := mkConst `Reader.right}))
    "declaration type mismatch"
  expectReplayError (deps.insert `Reader.Left (.defnInfo {lhs with value := rhs.value}))
    "declaration type mismatch"
  expectReplayError (deps.erase `Reader.Left) "unknown constant 'Reader.Left'"
  IO.println "changed proof, changed proposition and missing dependency rejected by kernel replay"

  -- A kernel can admit an axiom with exactly the old theorem's type.
  -- The separate policy check must reject this change of declaration kind.
  let demoted := deps.insert `Reader.left (.axiomInfo {
    toConstantVal := left.toConstantVal, isUnsafe := false })
  unless forbiddenAxioms demoted == #[`Reader.left] do
    throw (IO.userError "policy missed a theorem replaced by an axiom")
  let _ ← replayClosure demoted
  IO.println "theorem replaced by an axiom rejected by policy"

def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let (mods, decls) := args.span (· != "--roots")
  let env ← importModules (mods.toArray.map (fun s => {module := s.toName})) {}
  checkRejectedDependencies env
  checkChangedClosure env
  let roots := (decls.drop 1).map String.toName
  unless roots.contains `Adversarial.hidden && roots.contains `Reader.join do
    throw (IO.userError "missing control declarations")
  for name in roots do checkAxioms env name
  IO.println s!"axiom cross-check: {roots.length} declarations"

  -- Recheck named controls too, including counterexamples that the positive
  -- plans cannot use. Keep deliberately bad declarations out of this replay.
  let regular := roots.toArray.filter fun n => !(`Adversarial).isPrefixOf n
  let .ok checked := dependencies env regular |
    throw (IO.userError "failed to collect control dependencies")
  unless (forbiddenAxioms checked).isEmpty do
    throw (IO.userError "unapproved control axioms")
  let _ ← replayClosure checked
  IO.println s!"control replay: {regular.size} roots, {checked.size} declarations"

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
