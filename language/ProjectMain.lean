import language.Project
import language.ObservationGoal

open Lean Entalith.Audit Entalith.Language
open Entalith.Language.Project

private structure Root where
  contractName : String
  raw : String
  deriving FromJson, ToJson

private structure FileInput where
  moduleName : String
  plan : String
  exports : Array String
  root : Option Root
  proposals : Array Suggestion
  deriving FromJson, ToJson

private structure Request where
  files : Array FileInput
  share : Bool
  intern : Bool
  deriving FromJson, ToJson

private structure Answer where
  report : Json
  facts : Array Fact := #[]
  edges : Array Json := #[]
  recipes : Array Suggestion := #[]
  reused : Array String := #[]

private def checkFile (verifier : GraphVerifier) (earlier : Array Entry)
    (file : FileInput) (expected : Option Expectation) : IO Answer := do
  match parseDocument file.plan with
  | .error e => return {report := diagnostic e}
  | .ok doc =>
    let edges := doc.steps.filterMap fun l => (edge? l).map fun e =>
      (toJson e).setObjVal! "span" (location l.source.span)
    if doc.name != file.moduleName then
      return {edges, report := issueReport ⟨.denied, 1, s!"expected module {file.moduleName}"⟩}
    if let some r := file.root then
      if doc.contract.words[1]? != some r.contractName then
        return {edges, report := diagnostic ⟨.denied, doc.contract.pos 1,
          s!"expected contract {r.contractName}"⟩ (some doc)}
    match link doc expected earlier file.exports file.proposals with
    | .error e => return {edges, report := diagnostic e (some doc)}
    | .ok linked =>
      let p := linked.plan
      let goal := Terms.goal (expected.getD p.model.target)
      let checked ← verifier.check goal p.assembly
      let report := ((p.annotate false checked).setObjVal! "goal"
        (toJson goal.label)).setObjVal! "contract" (toJson doc.contract.words[1]?)
      let ok := (report.getObjVal? "code").toOption == some (toJson 0)
      return {edges, report, facts := if ok then linked.exports else #[],
              recipes := linked.inputs.recipes, reused := linked.inputs.reused}

private def evaluate (env : Environment) (req : Request) : IO Json := do
  let verifier ← graphVerifier env req.share req.intern
  let mut prior := #[]
  let mut results := #[]
  let mut hits := #[]
  for file in req.files do
    let selected ← file.root.mapM fun root => IO.ofExcept (RawGoal.read root.raw.toUTF8)
    let target := selected.map Prod.snd
    let result ← checkFile verifier prior file target
    prior := prior.push (⟨file.moduleName, result.facts⟩ : Entry)
    results := results.push (Json.mkObj [
      ("name", toJson file.moduleName), ("canonical", toJson (selected.map Prod.fst)),
      ("target", toJson target), ("edges", Json.arr result.edges),
      ("exports", Json.arr (result.facts.map Fact.record)), ("recipes", toJson result.recipes),
      ("report", result.report)])
    hits := hits.push (toJson result.reused)
  return Json.mkObj [("profile", observationProfile), ("input", toJson req),
    ("modules", Json.arr results),
    ("reused", Json.arr hits), ("work", ← verifier.work)]

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List Request ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := observationLibrary }] {}
  for req in requests do IO.println (← evaluate env req).compress
