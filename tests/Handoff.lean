import audit.Kernel
import experiments.handoff.Deletion
import experiments.handoff.History
import experiments.handoff.Packed

open Lean Entalith Entalith.Audit

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.handoff.Deletion},
                             {module := `experiments.handoff.History},
                             {module := `experiments.handoff.Packed}] {}
  let roots := #[
    ``Binary.Change.stillFeasible, ``Binary.Change.bypass,
    ``Binary.Change.requiredIffConflict, ``Binary.Change.patchRow,
    ``Binary.Change.replaceUsed, ``Binary.Change.associate,
    ``Binary.Change.composeFactor, ``Binary.Change.History.equations,
    ``Binary.Change.History.simultaneous, ``Binary.Change.History.determine,
    ``Binary.Change.History.oddImages, ``Binary.Change.History.pairCheck,
    ``Binary.Packed.coordinates,
    ``Binary.Packed.constant, ``Binary.Packed.above,
    ``Binary.Packed.bounded, ``Binary.Packed.roundtrip,
    ``Binary.Packed.canonical, ``Binary.Packed.combined,
    ``Binary.Packed.parityBits, ``Binary.Packed.product,
    ``Binary.Packed.witness, ``Binary.Packed.factor,
    ``Binary.Packed.direction, ``Binary.Packed.contradiction,
    ``Binary.Packed.printed, ``Binary.Packed.sound]
  let .ok ds := dependencies env roots | throw (IO.userError "missing handoff theorem")
  for ax in forbiddenAxioms ds do
    throw (IO.userError s!"unexpected axiom via {explainAxiom ds roots ax}")
  discard (replayClosure ds)
  IO.println s!"{roots.size} handoff theorems, {ds.size} declarations, {axiomNames ds}"
