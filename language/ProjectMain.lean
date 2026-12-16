import language.ProjectionGroup
import language.ObservationGoal
import language.ProjectDriver

open Entalith.Language

def main : List String → IO Unit :=
  Project.run ⟨observationLibrary, Terms.observationContract, RawGoal.read, Project.linkFile⟩
