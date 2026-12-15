import language.Elaborate
import audit.Kernel

open Lean Entalith.Audit Entalith.Language

/-- Require the expected type error in the same kernel that accepts
    the original. An arbitrary exception is not a negative result. -/
private def reject (kernel : Kernel.Environment) (goal : Name) : IO Unit := do
  let decl := Declaration.thmDecl {
    name := `Entalith.Checked.probe, levelParams := [], type := mkConst goal,
    value := mkConst `CutStudy.previous
  }
  match kernel.addDeclCore 0 0 decl none with
  | .error (.declTypeMismatch ..) => pure ()
  | _ => throw (IO.userError s!"expected a type mismatch for {goal}")

private def queueBounds : IO Json := do
  let env ← importModules #[{module := `experiments.session.Fair}] {}
  let names := #[`Entalith.Service.inside, `Entalith.Service.decreases,
                 `Entalith.Service.turns, `Entalith.Service.bounded]
  let .ok deps := dependencies env names | throw (IO.userError "queue dependency failure")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected queue axiom")
  let _ ← replayClosure deps
  return Json.mkObj [("theorems", toJson names.size), ("dependencies", toJson deps.size),
    ("axioms", toJson (axiomNames deps).toList)]

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected independent sampling goal")
  let claim : Request ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.session.Cuts}] {}
  let roots := #[`CutStudy.successAt, `CutStudy.refusalAt, `CutStudy.firstRefusal, `CutStudy.strictDrive,
    `CutStudy.noStateTest, `CutStudy.finish, `CutStudy.previous, `CutStudy.derived,
    `CutStudy.twoResumes, `CutStudy.checkedScreen, `CutStudy.checkedBand]
  let changes := #[`CutStudy.epoch, `CutStudy.order, `CutStudy.budget, `CutStudy.screen, `CutStudy.band,
    `CutStudy.rivalBand, `CutStudy.bytes, `CutStudy.event, `CutStudy.state]
  let used := (roots ++ changes).push `CutStudy.original ++ claim.goal.type.getUsedConstants
  let .ok deps := dependencies env used | throw (IO.userError "dependency failure")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected axiom")
  let k ← replayClosure deps
  checkTerm k claim.goal.type (mkConst `CutStudy.derived)
  checkAt k `CutStudy.original (mkConst `CutStudy.previous)
  for goal in changes do reject k goal
  checkAt k `CutStudy.screen (mkConst `CutStudy.checkedScreen)
  checkAt k `CutStudy.band (mkConst `CutStudy.checkedBand)
  IO.println (Json.mkObj [("service", ← queueBounds),
    ("theorems", toJson roots.size), ("different", toJson changes.size),
    ("dependencies", toJson deps.size), ("axioms", toJson (axiomNames deps).toList)]).compress
