import language.Codebook

open Lean Entalith.Language

/- A test driver supplies a judgment outside the ground packet language.
   The let expression reduces to the original proposition. The encoder must
   report the unsupported representation before any graph work is recorded. -/
private def probe : Project.Driver Unit Entalith.Codebook.Expectation Project.NoProposal :=
  { library := `library.codebook.Contract
    head := ``Entalith.Codebook.Contract
    describe := fun _ => none
    read := Book.read
    link := fun doc expected prior exports proposals => do
      let linked ← Book.link doc expected prior exports proposals
      if doc.name != "Original" then return linked
      let wrapped := Expr.letE `p (mkSort .zero) linked.goal.type (.bvar 0) false
      return {linked with goal := {linked.goal with type := wrapped}} }

def main : List String → IO Unit := Project.run probe
