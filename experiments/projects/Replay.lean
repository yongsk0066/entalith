import language.ObservationGoal
import language.Terms
import audit.Kernel

/- Apply independent proofs to the reviewer's actual root types. Every
   off-diagonal probe must be a type error in the same fresh kernel. -/
open Lean Entalith.Language Entalith.Audit

private def reject (k : Kernel.Environment) (goal : Expr) (proof : Name) : IO Unit := do
  let decl := Declaration.thmDecl {
    name := `Entalith.Checked.mismatch, levelParams := [], type := goal, value := mkConst proof
  }
  match k.addDeclCore 0 0 decl none with
  | .error (.declTypeMismatch ..) => pure ()
  | _ => throw (IO.userError s!"expected type mismatch for {proof}")

def main (args : List String) : IO Unit := do
  let proofs := #[`Fork.alarmResult, `Fork.serviceResult, `Fork.pulseResult, `Fork.alternateService]
  unless args.length == proofs.size do throw (IO.userError "expected four reviewer goals")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.projects.Fork}] {}
  let roots := proofs ++ #[`Fork.view_iff, `Fork.consumers, `Fork.reading, `Fork.replacement,
                           `Fork.lostProjection, `Fork.lostAlarm, `Fork.sharing_iff,
                           `Fork.boardViews, `Fork.fieldViews]
  let .ok deps := dependencies env roots | throw (IO.userError "missing reference")
  if let some n := (forbiddenAxioms deps)[0]? then
    throw (IO.userError s!"unexpected axiom {explainAxiom deps roots n}")
  let k ← replayClosure deps
  let mut rejected := 0
  for (file, correct) in args.zip proofs.toList do
    let (_, target) ← IO.ofExcept (RawGoal.read (← IO.FS.readBinFile file))
    let goal := (Terms.goal target).type
    for n in proofs do
      if n == correct then checkTerm k goal (mkConst n)
      else
        reject k goal n
        rejected := rejected + 1
  IO.println (Json.mkObj [("theorems", toJson roots.size), ("goals", toJson args.length),
    ("refused", toJson rejected), ("dependencies", toJson deps.size),
    ("axioms", toJson (axiomNames deps).toList)]).compress
