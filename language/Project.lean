import language.AffineReport
import language.Infer

/- Project operations extend the observation proof graph. They cannot change
   the branch parser, the independently chosen goal or the kernel policy. -/
namespace Entalith.Language.Project
open Lean Audit Infer

structure Suggestion where
  label : String
  recipe : Recipe
  deriving FromJson, ToJson

structure Edge where
  label : String
  provider : String
  exported : String
  branch : String
  deriving ToJson

/-- Only a checked, public step in an earlier module can supply this value. -/
structure Fact where
  label : String
  certificate : Certificate
  proof : Audit.Proof

/-- Include the exact projection and substitutions at the public boundary.
    The consumer's view remains private to its own judgment. -/
def Fact.record (f : Fact) : Json :=
  let c := f.certificate
  match c.evidence with
  | .projection value w =>
    let body : Recipe := ⟨c.subject.branch.source, value, w.input, w.mix⟩
    Json.mkObj [("label", toJson f.label), ("recipe", toJson body),
      ("theorem", toJson f.proof.app.name.toString)]
  | _ => .null

structure Entry where
  name : String
  facts : Array Fact

structure Binding where
  label : String
  certificate : Certificate
  rule : Application

structure Inputs where
  provided : Array Binding := #[]
  recipes : Array Suggestion := #[]
  reused : Array String := #[]

structure Linked where
  plan : AffinePlan
  inputs : Inputs
  exports : Array Fact

def edge? (l : Line) : Option Edge := do
  guard (l.form == "claim" && l.rule == "borrow")
  let [provider, exported, branch] := l.args | none
  return ⟨l.label, provider, exported, branch⟩

private def subject (model : Model) (l : Line) (slot : Nat) (name : String) :
    Checked Alternative := do
  let some a := model.subjects.find? (·.name == name) |
    invalid (l.source.argumentSpan slot) s!"unknown branch {name}"
  return a

private def mismatch (a b : Observation.Source) : String := Id.run do
  if a.epoch != b.epoch then return s!"epoch {a.epoch}, requested {b.epoch}"
  if a.branch != b.branch then return s!"branch {a.branch}, requested {b.branch}"
  if a.inputs != b.inputs then return s!"input width {a.inputs}, requested {b.inputs}"
  for (kind, x, y) in [("equation", a.equations, b.equations),
                       ("projection", a.project.rows, b.project.rows)] do
    if x.length != y.length then return s!"{kind} count {x.length}, requested {y.length}"
    for ((u, v), i) in (x.zip y).zipIdx do
      if u != v then return s!"{kind} row {i} differs"
    let (l, r) := if kind == "equation" then (a.rhs, b.rhs) else (a.project.offset, b.project.offset)
    if l != r then return s!"{kind} bit {(l ^^^ r).log2} differs"
  return "different judgment"

private def fromExport (model : Model) (l : Line) (prior : Array Entry) :
    Checked Binding := do
  let some edge := edge? l |
    invalid l.source.span "expected claim name using borrow(Module, proof, branch);"
  let some origin := prior.find? (·.name == edge.provider) |
    invalid (l.source.argumentSpan 0) s!"borrow requires an earlier module {edge.provider}"
  let some fact := origin.facts.find? (·.label == edge.exported) |
    denied (l.source.argumentSpan 1) s!"missing checked export {edge.provider}.{edge.exported}"
  let alt ← subject model l 2 edge.branch
  let .projection value _ := fact.certificate.evidence |
    invalid l.source.span "a projected value is required"
  let cert := {fact.certificate with subject := alt, block := ⟨l.source, #[]⟩}
  let needed := Terms.raw cert value
  unless needed.type == fact.proof.app.conclusion.type do
    let why := mismatch fact.certificate.subject.branch.source alt.branch.source
    denied (l.source.argumentSpan 2)
      s!"{edge.provider}.{edge.exported} does not prove the projection of {alt.name}, {why}"
  -- Keep the original checked expression for dependency discovery and for
  -- independent replay. The kernel can share this exact subterm locally.
  let rule : Application := {
    name := fact.proof.app.name, conclusion := needed, premises := [],
    cost := fact.proof.size, build := fun _ => fact.proof.term }
  return ⟨l.label, cert, rule⟩

private def inferred (model : Model) (l : Line) (hints : Array Suggestion)
    (inputs : Inputs) : Checked Inputs := do
  let [name] := l.args |
    invalid l.source.span "expected claim name using infer(branch);"
  let alt ← subject model l 0 name
  let prior := (hints.find? (·.label == l.label)).map (·.recipe)
  let (recipe, hit) ← (propose alt.branch.source prior).mapError fun why =>
    ⟨.pending, l.source.argumentSpan 0, s!"{l.label} cannot infer {name}, {why}"⟩
  let c : Certificate := ⟨l.label, ⟨l.source, #[]⟩, alt, recipe.evidence⟩
  return {provided := inputs.provided.push ⟨l.label, c, Terms.claim model.target c⟩,
          recipes := inputs.recipes.push ⟨l.label, recipe⟩,
          reused := if hit then inputs.reused.push l.label else inputs.reused}

private def resolveInputs (model : Model) (doc : Document) (prior : Array Entry)
    (hints : Array Suggestion) : Checked Inputs := do
  let mut inputs : Inputs := {}
  for l in doc.steps do
    if l.projectClaim then
      if l.rule == "borrow" then
        inputs := {inputs with provided := inputs.provided.push (← fromExport model l prior)}
      else
        inputs ← inferred model l hints inputs
      let some b := inputs.provided.back? | invalid l.source.span "missing input"
      let branch := b.certificate.subject.name
      if model.certificates.any (·.subject.name == branch) ||
          inputs.provided.any (fun p => p.label != l.label && p.certificate.subject.name == branch) then
        invalid l.source.span s!"duplicate evidence for {branch}"
  return inputs

private def exportedFacts (p : AffinePlan) (extra : List (String × Certificate))
    (labels : Array String) : Checked (Array Fact) := do
  let mut facts := #[]
  for label in labels do
    let some l := p.source.steps.find? (·.label == label) |
      invalid p.source.contract.span s!"missing export {label}"
    let some c := extra.lookup label <|> evidenceFor p.model l |
      invalid l.source.span s!"export {label} requires a projection claim"
    unless c.evidence matches .projection .. do
      invalid l.source.span s!"export {label} requires a projection claim"
    let some proof := p.assembly.steps.find? (·.step.label == label) |
      invalid l.source.span s!"missing proof for {label}"
    facts := facts.push (⟨label, c, proof⟩ : Fact)
  return facts

/-- Resolve every use anew. Remove only its data arguments from the local
    premise graph. The original instruction stays in the derivation report. -/
def link (doc : Document) (expected : Option Expectation) (prior : Array Entry)
    (exports : Array String) (hints : Array Suggestion) : Checked Linked := do
  unless doc.profile == .affine do denied doc.header.span "expected import affine"
  let model ← readModel doc
  if let some goal := expected then checkModel doc model goal
  let expanded ← expand model doc
  let inputs ← resolveInputs model expanded prior hints
  let extra := inputs.provided.toList.map fun p => (p.label, p.certificate)
  let graph ← proofPlan expanded
  let rule := fun (step : Step) => match inputs.provided.find? (·.label == step.label) with
    | some supplied => .ok supplied.rule
    | none => specialized model expanded extra step
  let goal := Terms.goal (expected.getD model.target)
  let p : AffinePlan := ⟨model, expanded, assemble goal rule graph⟩
  -- Preserve an assembly error before diagnosing an unavailable export.
  let facts ← if p.assembly.root.isOk then exportedFacts p extra exports else pure #[]
  return ⟨p, inputs, facts⟩

end Entalith.Language.Project
