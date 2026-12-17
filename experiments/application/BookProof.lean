import language.Codebook
import language.ObservationGoal
import language.Terms

/- Check a provider and one selected client, retaining the proof for
   subsequent composition against an independently supplied table. -/
namespace Application.BookProof
open Lean Entalith Entalith.Language Entalith.Audit

structure Test where
  data : String
  plan : String
  question : String
  original : String
  deriving FromJson

private def checked (verifier : GraphVerifier) (src : String) (prior : ModuleTable Unit)
    (root : Option Codebook.Expectation) (exports : Array String) :
    IO (ModuleTable Unit × Expr) := do
  let .ok doc := parseDocument src | throw (IO.userError "invalid source")
  let .ok item := Book.link doc root prior exports #[] | throw (IO.userError "invalid project")
  let result ← verifier.check item.goal item.assembly
  let some accepted := result.accepted | throw (IO.userError "failed project")
  let (next, _) ← IO.ofExcept (prior.add doc.name (some accepted)
    (item.offers.map fun o => (o.label, o.recipe)))
  let .ok term := item.assembly.root | throw (IO.userError "missing proof")
  return (next, term)

def derive (env : Environment) (input : Test) :
    IO (Codebook.Expectation × Language.Expectation × Array Expr × Expr) := do
  let (_, table) ← IO.ofExcept (Book.read input.question.toUTF8)
  let (_, obs) ← IO.ofExcept (RawGoal.read input.original.toUTF8)
  unless obs.branches.length == 1 && obs.epoch == table.table.epoch do
    throw (IO.userError "expected one branch at the selected epoch")
  let verifier ← graphVerifier env false
  let (prior, _) ← checked verifier input.data .empty none #["correct"]
  let (_, term) ← checked verifier input.plan prior (some table) #[]
  let branches := (Terms.goal obs).type.appArg!
  let branch := branches.appFn!.appArg!
  let target := (Book.goal table).type
  let params := #[target.appFn!.appArg!, target.appArg!, branch]
  return (table, obs, params, term)

end Application.BookProof
