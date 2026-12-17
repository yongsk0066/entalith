import language.Index
import language.AddressInput
import language.Obligations

namespace Entalith.Language.Analysis
open Lean Audit

abbrev Catalogue := List Challenge

structure Query where
  text : String
  selected : Option Request := none
  compact : Bool := false
  deriving FromJson

private def lookup (catalogue : Catalogue) (key : String) : Option Challenge :=
  catalogue.find? (·.target == key)

/-- Standalone navigation has no authority to choose an independent
    claim. Use the source interpretation for *assembly only*. A trace
    receives no program bytes and no condition is evaluated here. -/
private def preview (catalogue : Catalogue) (doc : Document) : Checked Request := do
  let localProfile : Challenge := {target := "", moduleName := "", goal := "", rules := []}
  match doc.profile with
  | .reviewed key =>
    let some review := lookup catalogue key |
      denied (doc.header.pos 2) s!"reviewed profile {key} unavailable in this installation"
    return {review, plan := "", subject := .reviewed none}
  | .affine =>
    let model ← readModel doc
    return {review := localProfile, plan := "", subject := .affine model.target}
  | .sampling =>
    let model ← SamplingProfile.read doc none
    return {review := localProfile, plan := "", subject := .sampling ⟨model.target, []⟩}
  | .codebook =>
    invalid doc.header.span "import codebook requires a project and an independent root"
  | .address =>
    let [block] := doc.blocks.toList | invalid doc.contract.span "expected one graph or focus"
    if block.header.words.head? == some "graph" then
      discard (Addr.graph doc.contract block)
    else
      discard (Addr.focus doc.contract block)
    invalid doc.header.span "import address requires a project and an independent root"
  | .wasm =>
    let (target, _) ← Invocation.describe doc none
    return {review := localProfile, plan := "", subject := .wasm ⟨target, []⟩}

private def templates (name : String) : Array Json :=
  let entry := fun (form rule arg : String) =>
    Json.mkObj [("form", toJson form), ("rule", toJson rule), ("input", toJson arg)]
  match name with
  | "affine" => #[entry "claim" "factor" "certificate", entry "claim" "contradiction" "certificate",
                   entry "claim" "infer" "branch",
                   entry "bridge" "observe" "raw claim", entry "compose" "agree" "branch proofs"]
  | "codebook" => #[entry "claim" "certify" "table", entry "claim" "borrow" "provider, export, filter",
                     entry "compose" "recover" "table proof", entry "compose" "refute" "table proof"]
  | "address" => #[entry "claim" "certify" "graph", entry "claim" "borrow" "provider, export, focus",
                    entry "compose" "locate" "graph proof"]
  | "wasm" => #[entry "claim" "execute" "trace"]
  | "sampling" => #[entry "claim" "calibrate" "candidates", entry "claim" "dispatch" "schedule",
                     entry "compose" "cover" "calibration and schedule",
                     entry "compose" "resolve" "coverage", entry "compose" "exclude" "calibration"]
  | _ => #[]

private def base (env : Environment) (catalogue : Catalogue) (h : Index.Header)
    (s : Scan) (selected compact : Bool) : Json := Id.run do
  let rules := ((lookup catalogue h.key).map (Obligations.registry env)).getD #[]
  let grammar := if h.plan then "plan" else "contract"
  let binding := if selected then "independent" else "preview"
  return Json.mkObj [("format", toJson "entalith.analysis/1"), ("approved", toJson false),
    ("grammar", toJson grammar), ("profile", toJson h.profile), ("challenge", toJson h.key),
    ("binding", toJson binding), ("available", toJson (catalogue.map (·.target))),
    ("index", Index.build h s.rows compact), ("rules", Json.arr rules),
    ("templates", Json.arr (templates h.profile)), ("issues", Json.arr #[]),
    ("applications", Json.arr #[]), ("events", Json.arr #[]), ("state", toJson "incomplete")]

private def problems (data : Json) (issues : Array Json) : Json :=
  data.setObjVal! "issues" (Json.arr issues)

private def assembled (data : Json) (goal : String) (lines : Array Line) (a : Assembly)
    (issue : Option Json) : Json := Id.run do
  let state := if issue.isSome then "blocked" else "assembled"
  let mut out := problems data issue.toList.toArray
  out := out.setObjVal! "state" (toJson state)
  out := out.setObjVal! "goal" (toJson goal)
  return out.setObjVal! "applications" (Json.arr (Obligations.nodes lines a))

private def contract (env : Environment) (catalogue : Catalogue) (data : Json)
    (doc : Document) (selected : Option Request) : Json := Id.run do
  let target : Checked Request := match selected with
    | some r => .ok r
    | none => preview catalogue doc
  let prepared := target.bind fun req => (elaborate env req doc).map (req, ·)
  let out := data.setObjVal! "root" (toJson doc.contract.words[1]?)
  match prepared with
  | .error e => return problems out #[diagnostic e (some doc)]
  | .ok (req, d) =>
    let mut view := assembled out req.goal.label d.source.steps d.assembly (Obligations.problem env req d)
    match d.interpretation with
    | .reviewed =>
      view := view.setObjVal! "focus" (toJson (Obligations.focus env req.review d))
    | .sampling _ | .wasm _ | .affine _ =>
      view := view.setObjVal! "rules" (Json.arr (Obligations.signatures d))
      if let .sampling m := d.interpretation then
        let info := SamplingProfile.inspect doc m
        view := view.setObjVal! "sampling" (SamplingProfile.inspectView m info)
        if selected.isSome && d.assembly.root.isOk then
          if let some edit := SamplingProfile.retention? m info then
            view := view.setObjVal! "retention" edit
      if let .affine model := d.interpretation then
        view := view.setObjVal! "model" (modelView model)
    return view.setObjVal! "events" (Json.arr (Obligations.events d))

private def atRow (rows : Array Row) (n : Nat) : Row :=
  (rows.find? (·.span.line == n)).getD ((rows.back?).getD default)

private def planIssue (rows : Array Row) (e : Issue) : Json :=
  diagnostic ⟨e.kind, (atRow rows e.line).span, e.detail⟩

/-- Original plans retain their target/derive reader and interpretation.
    Recovery tokens help navigation, never validation. -/
private def plan (env : Environment) (catalogue : Catalogue) (h : Index.Header)
    (data : Json) (rows : Array Row) (query : Query) : Json := Id.run do
  let key := (query.selected.map (·.review.target)).getD h.key
  let some review := lookup catalogue key |
    return problems data #[planIssue rows ⟨.denied, (rows[0]?.map (·.span.line)).getD 1,
      s!"reviewed profile {key} unavailable in this installation"⟩]
  match Audit.parse key query.text with
  | .error e => return problems data #[planIssue rows e]
  | .ok p =>
    let goal := named review.goal.toName
    let a := assemble goal (registered env review) p
    let lines := p.steps.map fun s =>
      (⟨atRow rows s.line, "derive", s.label, s.rule, s.args, .written⟩ : Line)
    let issue := match a.root with
      | .ok _ => none
      | .error e => some (planIssue rows e)
    return assembled (data.setObjVal! "root" (toJson p.conclusion)) goal.label lines a issue

/-- The original plan reader trims carriage returns at record edges and
    permits them inside comments. Keep the same columns in the navigation
    index. Only Audit.parse on the original text can admit a plan. -/
private def scanForIndex (text : String) : Scan := Id.run do
  let s := scan text
  if s.issues.isEmpty || text.utf8ByteSize > 16384 || !text.contains '\r' then return s
  let legacy := scan (text.replace "\r" " ")
  return if (Index.identify legacy.rows).plan then legacy else s

def analyze (env : Environment) (catalogue : Catalogue) (q : Query) : Json := Id.run do
  let s := scanForIndex q.text
  let h := Index.identify s.rows
  let data := base env catalogue h s q.selected.isSome q.compact
  if !s.issues.isEmpty then return problems data (s.issues.map (diagnostic ·))
  if h.plan then return plan env catalogue h data s.rows q
  match parseRows s.rows with
  | .error e => return problems data #[diagnostic e]
  | .ok doc => return contract env catalogue data doc q.selected

end Entalith.Language.Analysis
