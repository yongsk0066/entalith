import language.Project

/- A project-local library states a conjunction of raw projections. It has no
   display, common epoch or public result of its own. Every consumer checks
   its own branch and every caller-selected root still needs a contract. -/
namespace Entalith.Language.Project
open Lean Audit Infer

private def subjects (doc : Document) : Checked (Array (String × Observation.Source)) := do
  if doc.blocks.isEmpty || doc.blocks.size > 8 then
    invalid doc.contract.span "a projection group requires one to eight branches"
  let mut items : Array (String × Observation.Source) := #[]
  for b in doc.blocks do
    let (name, s, rest) ← readBranchSource b none
    if let some row := rest[0]? then
      invalid row.span "a projection group ends each branch after the project rows"
    if items.any (fun (_, t) => t.epoch == s.epoch && t.branch == s.branch) then
      invalid (b.header.pos 3) "duplicate branch at this epoch"
    items := items.push (name, s)
  return items

private def groupReport (doc : Document) (a : Assembly) (recipes : Array Suggestion)
    (base : Json) : Json :=
  let claims := recipes.map fun r =>
    Json.mkObj [("source", toJson r.recipe.subject), ("value", toJson r.recipe.value)]
  let model := Json.mkObj [("target", Json.mkObj [("projections", Json.arr claims)]),
    ("branches", toJson (doc.blocks.map (·.header.words[1]?))), ("certificates", .arr #[])]
  let report := (base.setObjVal! "derivation" (trace doc a)).setObjVal! "model" model
  explainIssue doc a report (fun _ => none) (fun _ _ r => r)

/-- Each branch has one inference. Export all the claims, in the order
    selected by the manifest. The conjunction follows source order. -/
private def group (doc : Document) (expected : Option Expectation)
    (exports : Array String) (hints : Array Suggestion) : Checked (Linked Recipe Recipe) := do
  unless doc.profile == .affine do denied doc.header.span "expected import affine"
  if expected.isSome then
    denied (doc.contract.pos 3) "a projection group cannot replace a selected root"
  if let some row := doc.conclusion then
    invalid row.span "a projection group concludes all its claims"
  let branches ← subjects doc
  let mut used := #[]
  let mut recipes : Array Suggestion := #[]
  let mut reused := #[]
  let mut rules : List (String × Application) := []
  let mut steps : Array Step := #[]
  for l in doc.steps do
    unless l.form == "claim" && l.rule == "infer" do
      invalid l.source.span "a projection group requires claim name using infer(branch);"
    let [name] := l.args | invalid l.source.span "expected one branch"
    let some (_, s) := branches.find? (·.1 == name) |
      invalid (l.source.argumentSpan 0) s!"unknown branch {name}"
    if used.contains name then invalid l.source.span s!"duplicate evidence for {name}"
    unless exports.contains l.label do invalid (l.source.pos 1) s!"unpublished claim {l.label}"
    let (recipe, hit) ← inferStep l name s hints
    used := used.push name
    if hit then reused := reused.push l.label
    recipes := recipes.push ⟨l.label, recipe⟩
    let line := l.source.span.line
    let app := Terms.projection line l.label name s recipe.value recipe.witness
    rules := (l.label, app) :: rules
    steps := steps.push ⟨line, l.label, l.rule, []⟩
  for b in doc.blocks do
    unless b.header.words[1]?.any used.contains do
      throw ⟨.pending, b.header.span, "a projection branch needs a claim"⟩
  let offers ← exports.mapM fun label => do
    let some offer := recipes.find? (·.label == label) |
      invalid doc.contract.span s!"missing export {label}"
    pure offer
  let mut expanded := doc
  let line := doc.contract.span.line
  let slots := rules.reverse.map fun (name, app) => (name, app.conclusion)
  if let first :: second :: rest := slots then
    let label := "@exports"
    let args := slots.map Prod.fst
    let row : Line := ⟨doc.contract, "compose", label, "all", args, .generated⟩
    expanded := {doc with steps := doc.steps.push row}
    rules := (label, together s!"All {String.intercalate ", " args}" first second rest) :: rules
    steps := steps.push ⟨line, label, row.rule, args⟩
  let (root, last) :: _ := rules | invalid doc.contract.span "empty projection group"
  let rule := fun (step : Step) =>
    match rules.lookup step.label with
    | some app => .ok app
    | none => .error ⟨.invalid, step.line, "no such claim"⟩
  let a := assemble last.conclusion rule ⟨steps, root, line⟩
  return ⟨last.conclusion, a, groupReport expanded a recipes, offers, recipes, reused⟩

def linkFile (doc : Document) (expected : Option Expectation) (prior : ModuleTable Recipe)
    (exports : Array String) (hints : Array Suggestion) : Linking (Linked Recipe Recipe) :=
  if doc.projectionGroup then localCheck (group doc expected exports hints)
  else link doc expected prior exports hints

end Entalith.Language.Project
