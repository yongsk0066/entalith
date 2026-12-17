import audit.Kernel
import experiments.handoff.Fixtures

open Lean Entalith Entalith.Audit

private def benchmark (env : Environment) (usePacked : Bool) (values : Array Nat)
    (ok : Bool) : IO Unit := do
  let (fn, sound) := if usePacked then
    (``Binary.Fixtures.packed, ``Binary.Packed.sound)
  else
    (``Binary.Fixtures.individual, ``Binary.factor_sound)
  let roots := #[fn, sound, ``Eq.refl, ``Bool.true, ``Bool.false]
  let start ← IO.monoNanosNow
  let .ok deps := dependencies env roots | throw (IO.userError "missing fixture")
  for ax in forbiddenAxioms deps do
    throw (IO.userError s!"unexpected axiom via {explainAxiom deps roots ax}")
  let kernel ← replayClosure deps
  let ready ← IO.monoNanosNow
  let result := if ok then mkConst ``Bool.true else mkConst ``Bool.false
  let check := mkAppN (mkConst fn) (values.map mkNatLit)
  let claim := mkApp3 (mkConst ``Eq [.succ .zero]) (mkConst ``Bool) check result
  checkTerm kernel claim (mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) result)
  let finish ← IO.monoNanosNow
  IO.println s!"{usePacked} {deps.size} {ready-start} {finish-ready}"

def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.handoff.Fixtures}] {}
  let some (order :: ok :: values) := args.mapM String.toNat?
    | throw (IO.userError "expected decimal fixture")
  unless values.length == 11 && order < 2 && ok < 2 do
    throw (IO.userError "invalid fixture")
  for packed in [order == 1, order == 0] do
    benchmark env packed values.toArray (ok == 1)
