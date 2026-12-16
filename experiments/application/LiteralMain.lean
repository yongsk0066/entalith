import experiments.application.Literal
import experiments.callers.Audit
import language.Codebook
import language.ObservationGoal
import language.Terms

/- Rebuild each provider and consumer as a project. The connection itself
   takes the resulting proof term and the question from the original trial. -/
open Lean Entalith Entalith.Language Entalith.Audit CallerAudit

private structure Test where
  data : String
  plan : String
  question : String
  original : String
  deriving FromJson

private def checked (verifier : GraphVerifier) (src : String) (prior : ModuleTable Codebook.Table)
    (root : Option Codebook.Expectation) (exports : Array String) :
    IO (ModuleTable Codebook.Table × Expr) := do
  let .ok doc := parseDocument src | throw (IO.userError "invalid source")
  let .ok item := Book.link doc root prior exports #[] | throw (IO.userError "invalid project")
  let result ← verifier.check item.goal item.assembly
  let some accepted := result.accepted | throw (IO.userError "failed project")
  let (next, _) ← IO.ofExcept (prior.add doc.name (some accepted)
    (item.offers.map fun o => (o.label, o.recipe)))
  let .ok term := item.assembly.root | throw (IO.userError "missing proof")
  return (next, term)

private structure LiteralProof where
  params : Array Expr
  term : Expr

private def prepare (env : Environment) (input : Test) : IO LiteralProof := do
  let (_, table) ← IO.ofExcept (Book.read input.question.toUTF8)
  let (_, obs) ← IO.ofExcept (RawGoal.read input.original.toUTF8)
  unless obs.branches.length == 1 && obs.epoch == table.table.epoch &&
      obs.width == 3 && obs.answer == 2 do throw (IO.userError "different primary task")
  let verifier ← graphVerifier env false
  let (prior, _) ← checked verifier input.data .empty none #["correct"]
  let (_, term) ← checked verifier input.plan prior (some table) #[]
  let branches := (Terms.goal obs).type.appArg!
  let branch := branches.appFn!.appArg!
  let target := (Book.goal table).type
  let params := #[target.appFn!.appArg!, target.appArg!, branch]
  return ⟨params, mkAppN (mkConst ``Application.Literal.link) (params ++ #[term, Terms.reflTrue])⟩

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected literal data file")
  let cases : Array Test ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  unless cases.size == 3 do throw (IO.userError "expected three tests")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `library.codebook.Contract}] {}
  let proofs ← cases.mapM (prepare env)
  let roots := proofs.foldl (fun names p => names ++ p.term.getUsedConstants)
    #[``Application.Literal.Corresponds]
  let (k, report) ← kernel #[`experiments.application.Literal] (roots.toList.eraseDups.toArray.qsort Name.lt)
  for p in proofs do
    let goal := mkAppN (mkConst ``Application.Literal.Corresponds) p.params
    checkTerm k goal p.term
  for i in [:proofs.size] do
    let some p := proofs[i]? | throw (IO.userError "missing proof")
    let some other := proofs[(i + 1) % proofs.size]? | throw (IO.userError "missing control")
    let changed := p.params.set! 2 other.params[2]!
    let test := mkAppN (mkConst ``Application.Literal.check) changed
    let .ok false := Kernel.isDefEq (Environment.ofKernelEnv k) {} test (mkConst `Bool.true) |
      throw (IO.userError "different filter agreed")
  IO.println ((report.setObjVal! "tables" (toJson proofs.size)).compress)
