import language.ProjectionGroup
import language.ObservationGoal

open Lean Entalith.Audit Entalith.Language
open Entalith.Language.Infer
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

/-- Record the exact ground expressions consumed by this profile. A name and
    an inventory of dependencies alone cannot detect a changed translation.
    The host hashes this data for comparison. No proof is built from it. -/
private def formula : Expr → Except String Json
  | .lit (.natVal n) => pure (toJson n)
  | .app f x => do return .arr #[← formula f, ← formula x]
  | .const n levels => do
    -- In a constant pair the first element is a string. A term is
    -- always a number or an array, so application pairs are disjoint.
    let name := n.toString
    unless name.toName == n && levels.all (· == .zero) do
      throw "unsupported observation constant or universe"
    return .arr #[toJson name, toJson levels.length]
  | _ => throw "expected an observation proposition built from ground applications"

private def formulas (linked : Linked) : Except String Json := do
  let steps ← linked.assembly.steps.mapM fun p => do
    return Json.arr #[toJson p.step.label, ← formula p.app.conclusion.type]
  return .arr #[← formula linked.goal.type, .arr steps]

private structure Answer where
  report : Json
  accepted : Option CheckedModule := none
  types : Json := .null
  offers : Array Suggestion := #[]
  edges : Array Json := #[]
  recipes : Array Suggestion := #[]
  reused : Array String := #[]

private def checkFile (verifier : GraphVerifier) (earlier : ModuleTable Recipe)
    (file : FileInput) (expected : Option Expectation) : IO Answer := do
  match parseDocument file.plan with
  | .error e => return {report := diagnostic e}
  | .ok doc =>
    let edges := doc.steps.filterMap fun l => (edge? l).map fun e =>
      (toJson e).setObjVal! "span" (location l.source.span)
    if doc.name != file.moduleName then
      return {edges, report := diagnostic ⟨.denied, doc.moduleRow.pos 1,
        s!"expected module {file.moduleName}"⟩ (some doc)}
    if let some r := file.root then
      if doc.contract.words[1]? != some r.contractName then
        return {edges, report := diagnostic ⟨.denied, doc.contract.pos 1,
          s!"expected contract {r.contractName}"⟩ (some doc)}
    match linkFile doc expected earlier file.exports file.proposals with
    | .error e =>
      let report := diagnostic e.issue (some doc)
      let report := match e.blocked with
        | some label => report.setObjVal! "blocked_import" (toJson label)
        | none => report
      return {edges, report}
    | .ok linked =>
      let verdict ← verifier.check linked.goal linked.assembly
      let report := ((linked.annotate verdict.report).setObjVal! "goal"
        (toJson linked.goal.label)).setObjVal! "contract" (toJson doc.contract.words[1]?)
      let types ← if verdict.accepted.isSome then IO.ofExcept (formulas linked) else pure Json.null
      return {edges, report, types, accepted := verdict.accepted, offers := linked.offers,
              recipes := linked.recipes, reused := linked.reused}

private def evaluate (env : Environment) (req : Request) : IO Json := do
  let verifier ← graphVerifier env req.share req.intern
  let mut prior : ModuleTable Recipe := .empty
  let mut results := #[]
  let mut hits := #[]
  for file in req.files do
    let selected ← file.root.mapM fun root => IO.ofExcept (RawGoal.read root.raw.toUTF8)
    let target := selected.map Prod.snd
    let result ← checkFile verifier prior file target
    -- Source diagnostics come before replay. A disagreement between the
    -- approved reader, linker and checked labels invalidates this run.
    let (next, facts) ← IO.ofExcept <| prior.add file.moduleName result.accepted
      (result.offers.map fun o => (o.label, o.recipe))
    prior := next
    results := results.push (Json.mkObj [
      ("name", toJson file.moduleName), ("canonical", toJson (selected.map Prod.fst)),
      ("target", toJson target), ("edges", Json.arr result.edges),
      ("exports", Json.arr (facts.map record)), ("recipes", toJson result.recipes),
      ("types", result.types), ("report", result.report)])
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
