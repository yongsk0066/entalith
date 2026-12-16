import language.ProjectionGroup
import language.ObservationGoal
import language.ProjectDriver

open Entalith.Language

def main : List String → IO Unit :=
  Project.run ⟨observationLibrary, Terms.observationContract,
    fun r => some (Lean.toJson r), RawGoal.read, Project.linkFile⟩
