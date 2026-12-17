import audit.Kernel
import experiments.handoff.Deletion

open Lean Entalith Entalith.Audit

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.handoff.Deletion}] {}
  let roots := #[
    ``Binary.Change.stillFeasible, ``Binary.Change.bypass, ``Binary.Change.requiredIffConflict]
  let .ok ds := dependencies env roots | throw (IO.userError "missing handoff theorem")
  for ax in forbiddenAxioms ds do
    throw (IO.userError s!"unexpected axiom via {explainAxiom ds roots ax}")
  discard (replayClosure ds)
  IO.println s!"{roots.size} handoff theorems, {ds.size} declarations, {axiomNames ds}"
