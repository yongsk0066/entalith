import language.Elaborate
import language.ObservationGoal
import audit.Kernel

/- Cross-check the reviewer's actual JSON-to-expression path against
   independently written theorem types. Never load these references in
   the production environment. -/
open Lean Entalith.Language Entalith.Audit

def main (args : List String) : IO Unit := do
  let path :: inputs := args | throw (IO.userError "expected reference requests")
  unless inputs.length == 4 do throw (IO.userError "expected four independent observation files")
  let requests : List Request ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  let refs := [`Reference.twoViews, `Reference.publicParity, `Reference.mixed, `Reference.lateSample,
    `Reference.session, `Reference.neighbor, `Reference.relabeled]
  unless requests.length == refs.length do throw (IO.userError "unexpected reference count")
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `proofs.Observation }, { module := `tests.TraceReference }] {}
  let .ok deps := dependencies env refs.toArray | throw (IO.userError "missing reference")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected reference assumption")
  let kernel ← replayClosure deps
  for ((req, correct), i) in (requests.zip refs).zipIdx do
    let mut goal := req.goal.type
    if let some file := inputs[i]? then
      let (_, target) ← IO.ofExcept (RawGoal.read (← IO.FS.readBinFile file))
      let actual := (Terms.goal target).type
      unless actual == goal do throw (IO.userError s!"two goal readers disagree at {correct}")
      goal := actual
    for n in refs do
      let some info := env.find? n | throw (IO.userError s!"missing {n}")
      let .ok same := Kernel.isDefEq (Environment.ofKernelEnv kernel) {} goal info.type |
        throw (IO.userError "kernel comparison failed")
      unless same == (n == correct) do throw (IO.userError s!"{correct} compared to {n}")
    checkTerm kernel goal (mkConst correct)
    IO.println correct
