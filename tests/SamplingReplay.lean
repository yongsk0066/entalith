import language.Elaborate
import audit.Kernel

open Lean Entalith.Audit Entalith.Language

/- Compare the real goal translation with an independent typed theorem.
   Its witnesses, schedule and the hand proof stay outside the driver. -/
def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected independent targets")
  let tests : List (Request × Bool) ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.sampling.Reference}, {module := `tests.Sampling}] {}
  let roots := #[`PairReference.byHand, `PairReference.exhaustive, `PairReference.summarized,
    `PairReference.pending, `PairReference.partialCover, `PairReference.inconclusive,
    `SampleTests.sharp, `Entalith.Search.cancelled, `Entalith.Search.Frontier.unknown,
    `Entalith.Search.simulation, `Entalith.Sampling.link,
    `Entalith.Wasm.Masked.sound, `Entalith.Search.Frontier.settled_iff,
    `Entalith.Sampling.refuted, `PairReference.nonempty]
  let used := tests.foldl (fun acc item => acc ++ item.1.goal.type.getUsedConstants) roots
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
  IO.println s!"{tests.length} independent goals x 3 derivations, {roots.size} test roots"
