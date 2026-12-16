import experiments.application.Literal
import experiments.application.Archive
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

private structure LiteralProof where
  table : Codebook.Table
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
  return ⟨table.table, params, mkAppN (mkConst ``Application.Literal.link) (params ++ #[term, Terms.reflTrue])⟩

/- Generate compact decoder candidates outside the proof. All 256 entries
   for each writer are checked again inside the kernel. -/
open Application.Archive in
private def decoder (t : Codebook.Table) : Nat := Id.run do
  let mut entries := 0
  for i in [:256] do
    let value := token t i &&& mask positions
    entries := entries ||| ((i / 32) <<< offset value)
  return entries

private def archive (a b c : Codebook.Table) : IO Json := do
  let tables := #[a, b, c].map fun t => (Book.premise t).type.appArg!
  let first := mkRawNatLit (decoder a)
  let second := mkRawNatLit (decoder b)
  let goal := mkAppN (mkConst ``Application.Archive.Design) tables
  let term := mkAppN (mkConst ``Application.Archive.design)
    (tables ++ #[first, second, Terms.reflTrue])
  let roots := (#[``Application.Archive.Design] ++ term.getUsedConstants).toList.eraseDups
  let (k, report) ← kernel #[`experiments.application.Archive] (roots.toArray.qsort Name.lt)
  checkTerm k goal term
  let other := mkAppN (mkConst ``Application.Archive.Design)
    (#[b, a, c].map fun t => (Book.premise t).type.appArg!)
  reject k other term
  let wrong := mkAppN (mkConst ``Application.Archive.check) (tables ++ #[second, first])
  let .ok true := Kernel.isDefEq (Environment.ofKernelEnv k) {} wrong (mkConst `Bool.false) |
    throw (IO.userError "swapped decoder entries agreed")
  return report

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
  let [a, b, c] := proofs.toList | throw (IO.userError "expected three writers")
  let design ← archive a.table b.table c.table
  let result := report.setObjVal! "tables" (toJson proofs.size)
  IO.println ((result.setObjVal! "archive" design).compress)
