import language.Linking
import language.SourceReport

/- The installed entry point fixes the library, goal decoder and linker.
   Project files carry data only. Each request starts with an empty table. -/
namespace Entalith.Language.Project
open Lean Audit

structure Driver (α β ρ : Type) where
  library : Name
  head : Name
  describe : α → Option Json
  read : ByteArray → Except String (String × β)
  link : Document → Option β → ModuleTable α → Array String → Array (Offer ρ) → Linking (Linked α ρ)

def Driver.identity {α β ρ : Type} (d : Driver α β ρ) : Json :=
  Json.mkObj [("library", toJson d.library.toString), ("goal", toJson d.head.toString)]

def localProof {α : Type} (doc : Document) (plan : Plan) (target : Judgment) (model : Json)
    (rules : List (String × Application)) (offers : Array (Offer α))
    (evidence : Array Json) : Linked α NoProposal :=
  let rule := fun (step : Step) => match rules.lookup step.label with
    | some app => .ok app
    | none => .error ⟨.invalid, step.line, "unknown project step"⟩
  let assembly := assemble target rule plan
  let report := fun (base : Json) =>
    let detail := Json.mkObj [("target", model), ("certificates", Json.arr evidence)]
    let info := ((base.setObjVal! "model" detail).setObjVal! "derivation" (trace doc assembly))
    explainIssue doc assembly info (fun _ => none) (fun _ _ r => r)
  ⟨target, assembly, report, offers, #[], #[]⟩

/-- Local data providers have one checked export. Both the graph and
    the table use this shape. Their evidence and theorem differ. -/
def singleClaim {α : Type} (doc : Document) (name : String) (exports : Array String)
    (target : Judgment) (model : Json) (evidence : Array Json) (item : α)
    (app : Application) : Checked (Linked α NoProposal) := do
  let [l] := doc.steps.toList | invalid doc.contract.span "expected one provider claim"
  unless l.form == "claim" && l.rule == "certify" && l.args == [name] do
    invalid l.source.span s!"expected claim name using certify({name});"
  let plan ← proofPlan doc
  let offers ← exports.mapM fun label => do
    unless l.label == label do invalid doc.contract.span s!"missing export {label}"
    pure (⟨label, item⟩ : Offer α)
  return localProof doc plan target model [(l.label, app)] offers evidence

private structure Root where
  contractName : String
  raw : String
  deriving FromJson, ToJson

private structure FileInput (ρ : Type) where
  moduleName : String
  plan : String
  exports : Array String
  root : Option Root
  proposals : Array (Offer ρ)
  deriving FromJson, ToJson

private structure Request (ρ : Type) where
  files : Array (FileInput ρ)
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
      throw "unsupported ground constant or universe"
    return .arr #[toJson name, toJson levels.length]
  | _ => throw "expected a proposition built from ground applications"

private def formulas {α ρ : Type} (linked : Linked α ρ) : Except String Json := do
  let steps ← linked.assembly.steps.mapM fun p => do
    return Json.arr #[toJson p.step.label, ← formula p.app.conclusion.type]
  return .arr #[← formula linked.goal.type, .arr steps]

private structure Answer (α ρ : Type) where
  report : Json
  accepted : Option CheckedModule := none
  types : Json := .null
  offers : Array (Offer α) := #[]
  edges : Array Json := #[]
  recipes : Array (Offer ρ) := #[]
  reused : Array String := #[]

variable {α β ρ : Type}

private def checkFile (profile : Driver α β ρ) (verifier : GraphVerifier) (earlier : ModuleTable α)
    (file : FileInput ρ) (expected : Option β) : IO (Answer α ρ) := do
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
    match profile.link doc expected earlier file.exports file.proposals with
    | .error e =>
      let report := diagnostic e.issue (some doc)
      let report := match e.blocked with
        | some label => report.setObjVal! "blocked_import" (toJson label)
        | none => report
      return {edges, report}
    | .ok linked =>
      -- Record the judgments before the verifier can commit shared terms.
      let types ← match formulas linked with
        | .ok data => pure data
        | .error reason =>
          return {edges, report := diagnostic ⟨.invalid, doc.contract.span, reason⟩ (some doc)}
      let verdict ← verifier.check linked.goal linked.assembly
      let report := ((linked.annotate verdict.report).setObjVal! "goal"
        (toJson linked.goal.label)).setObjVal! "contract" (toJson doc.contract.words[1]?)
      return {edges, report, types := if verdict.accepted.isSome then types else Json.null,
              accepted := verdict.accepted, offers := linked.offers,
              recipes := linked.recipes, reused := linked.reused}

variable [ToJson β] [ToJson ρ]

private def evaluate (profile : Driver α β ρ) (env : Environment) (req : Request ρ) : IO Json := do
  let verifier ← graphVerifier env req.share req.intern
  let mut prior : ModuleTable α := .empty
  let mut results := #[]
  let mut hits := #[]
  for file in req.files do
    let selected ← file.root.mapM fun root => IO.ofExcept (profile.read root.raw.toUTF8)
    let target := selected.map Prod.snd
    let result ← checkFile profile verifier prior file target
    -- Source diagnostics come before replay. A disagreement between the
    -- approved reader, linker and checked labels invalidates this run.
    let (next, facts) ← IO.ofExcept <| prior.add file.moduleName result.accepted
      (result.offers.map fun o => (o.label, o.recipe))
    prior := next
    results := results.push (Json.mkObj [
      ("name", toJson file.moduleName), ("canonical", toJson (selected.map Prod.fst)),
      ("target", toJson target), ("edges", Json.arr result.edges),
      ("exports", Json.arr (facts.map (record profile.describe))), ("recipes", toJson result.recipes),
      ("types", result.types), ("report", result.report)])
    hits := hits.push (toJson result.reused)
  return Json.mkObj [("profile", profile.identity), ("input", toJson req),
    ("modules", Json.arr results),
    ("reused", Json.arr hits), ("work", ← verifier.work)]

def run [FromJson ρ] (profile : Driver α β ρ) (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List (Request ρ) ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := profile.library }] {}
  for req in requests do IO.println (← evaluate profile env req).compress

end Entalith.Language.Project
