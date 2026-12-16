import language.Elaborate
import audit.Kernel

open Lean Entalith.Audit Entalith.Language

/- Compare the real goal translation with an independent typed theorem.
   Its witnesses, schedule and the hand proof stay outside the driver. -/
def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected independent targets")
  let (tests, edits) : List (Request × Bool) × List Request ←
    IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  let [wide, unused, rival, empty] := edits | throw (IO.userError "expected four band edits")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.sampling.Continuation},
    {module := `library.search.Retention}, {module := `tests.Sampling}] {}
  let roots := #[`PairReference.byHand, `PairReference.exhaustive, `PairReference.summarized,
    `PairReference.pending, `PairReference.partialCover, `PairReference.inconclusive,
    `SampleTests.sharp, `Entalith.Search.cancelled, `Entalith.Search.Frontier.unknown,
    `Entalith.Search.simulation, `Entalith.Sampling.link,
    `Entalith.Wasm.Masked.sound, `Entalith.Search.Frontier.settled_iff,
    `Entalith.Sampling.refuted, `PairReference.nonempty]
  let retention := #[`Entalith.Search.uniqueRetention, `Entalith.Search.repairRetention]
  let study := #[`ContinuationStudy.replayAppend, `ContinuationStudy.continueCover,
    `ContinuationStudy.resumed, `ContinuationStudy.identicalState, `ContinuationStudy.sameConclusion,
    `ContinuationStudy.resolveAt, `ContinuationStudy.fromPause, `ContinuationStudy.reached,
    `ContinuationStudy.transferScene, `ContinuationStudy.wider,
    `ContinuationStudy.differsAt22, `ContinuationStudy.unusedReturn, `ContinuationStudy.differentByte,
    `ContinuationStudy.missing]
  let claims := edits ++ tests.map Prod.fst
  let used := claims.foldl (fun acc req => acc ++ req.goal.type.getUsedConstants) (roots ++ study ++ retention)
  let .ok deps := dependencies env used | throw (IO.userError "missing test dependency")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected test axiom")
  let kernel ← replayClosure deps
  for (request,expected) in tests do
    for name in roots.extract 0 3 do
      let some ref := env.find? name | throw (IO.userError "reference unavailable")
      let .ok same := Kernel.isDefEq (Environment.ofKernelEnv kernel) {} request.goal.type ref.type |
        throw (IO.userError "goal comparison failed")
      unless same == expected do throw (IO.userError s!"goal comparison differs at {name}")
      if same then checkTerm kernel request.goal.type (mkConst name)
  let some (original, true) := tests.head? | throw (IO.userError "expected original goal first")
  checkTerm kernel original.goal.type (mkConst `ContinuationStudy.resumed)
  checkTerm kernel wide.goal.type (mkConst `ContinuationStudy.wider)
  checkTerm kernel unused.goal.type (mkConst `ContinuationStudy.unusedReturn)
  checkTerm kernel (mkApp (mkConst ``Not) rival.goal.type) (mkConst `ContinuationStudy.differentByte)
  checkTerm kernel (mkApp (mkConst ``Not) empty.goal.type) (mkConst `ContinuationStudy.missing)
  IO.println s!"{retention.size} generic repair roots"
  IO.println s!"{study.size} study roots, {edits.length} endpoint checks"
  IO.println s!"{tests.length} independent goals x 3 derivations, {roots.size} test roots"
