import language.Terms
import language.Infer

namespace Entalith.Language
open Lean Audit Infer

def instruction (doc : Document) (step : Step) : Result Line := do
  let some l := doc.steps.find? (·.label == step.label) |
    throw ⟨.invalid, step.line, "missing source step"⟩
  return l

def evidenceFor (model : Model) (l : Line) : Option Certificate := do
  guard l.takesCertificate
  let [id] := l.args | none
  model.certificates.find? (·.name == id)

def specialized (model : Model) (doc : Document)
    (provided : List (String × Certificate)) (step : Step) :
    Result Application := do
  let l ← instruction doc step
  match l.form, l.rule with
  | "claim", "factor" | "claim", "contradiction" =>
    let some cert := evidenceFor model l |
      throw ⟨.invalid, step.line, s!"{l.rule} requires one declared certificate"⟩
    if cert.rule != l.rule then
      throw ⟨.denied, step.line, s!"{cert.name} requires {cert.rule}"⟩
    return Terms.claim model.target cert
  | "bridge", "observe" =>
    let [arg] := step.args |
      throw ⟨.invalid, step.line, "observe requires one raw claim"⟩
    let localProof := (doc.steps.find? (·.label == arg)).bind (evidenceFor model)
    let some cert := provided.lookup arg <|> localProof |
      throw ⟨.denied, step.line, s!"observe requires a raw claim, received {arg}"⟩
    match cert.evidence with
    | .projection value _ => return Terms.observe model.target cert value step.line
    | .observation .. =>
      throw ⟨.denied, step.line, s!"{arg} already gives an observation, observe requires a raw claim"⟩
    | .contradiction .. =>
      throw ⟨.denied, step.line, s!"{arg} proves impossibility, observe requires a raw claim"⟩
  | "compose", "agree" => Terms.agree model step.line
  | _, _ => throw ⟨.invalid, step.line, s!"unsupported affine step {l.form} using {l.rule}"⟩

/-- Expand a family before proof checking. The reviewed branch list fixes
    the order. A missing certificate leaves the corresponding premise of
    agree open. No evidence after the gap is treated as established. -/
def expand (model : Model) (doc : Document) : Checked Document := do
  if let some join := doc.steps.find? (·.origin == .family) then
    if doc.steps.size != 1 then
      invalid join.source.span "over branches must be the only proof step"
    let mut lines := #[]
    let mut args := #[]
    for a in model.subjects do
      let some c := model.certificates.find? (·.subject.name == a.name) | break
      let fact := a.name ++ "." ++ c.rule
      let view := a.name ++ ".observe"
      lines := lines.push (⟨c.block.header, "claim", fact, c.rule, [c.name], .generated⟩ : Line)
      if let .projection .. := c.evidence then
        lines := lines.push ⟨c.block.header, "bridge", view, "observe", [fact], .generated⟩
        args := args.push view
      else
        args := args.push fact
    return {doc with steps := lines.push {join with args := args.toList}}
  for l in doc.steps do
    if l.takesCertificate && (evidenceFor model l).isNone then
      invalid (l.source.pos 5) s!"{l.rule} requires one declared certificate"
  for c in model.certificates do
    unless doc.steps.any (fun l => l.takesCertificate && l.args.contains c.name) do
      invalid (c.block.header.pos 1) s!"unused certificate {c.name}"
  return doc

structure AffinePlan where
  model : Model
  source : Document
  assembly : Assembly

structure Suggestion where
  label : String
  recipe : Recipe
  deriving FromJson, ToJson

structure ResolvedClaim where
  label : String
  certificate : Certificate
  rule : Application

structure Resolution where
  provided : Array ResolvedClaim := #[]
  recipes : Array Suggestion := #[]
  reused : Array String := #[]

/-- A source line alone cannot explain which import failed. Local errors
    can occupy the same span as a valid borrow. -/
structure LinkIssue where
  issue : Diagnostic
  blocked : Option String := none

abbrev Linking := Except LinkIssue

def localCheck {α : Type} (check : Checked α) : Linking α :=
  check.mapError fun issue => {issue}

def claimSubject (model : Model) (l : Line) (slot : Nat) (name : String) :
    Checked Alternative := do
  let some a := model.subjects.find? (·.name == name) |
    invalid (l.source.argumentSpan slot) s!"unknown branch {name}"
  return a

def inferStep (l : Line) (name : String) (s : Observation.Source) (hints : Array Suggestion) :
    Checked (Recipe × Bool) :=
  let prior := (hints.find? (·.label == l.label)).map (·.recipe)
  (propose s prior).mapError fun why =>
    ⟨.pending, l.source.argumentSpan 0, s!"{l.label} cannot infer {name}, {why}"⟩

private def inferred (model : Model) (l : Line) (hints : Array Suggestion)
    (inputs : Resolution) : Checked Resolution := do
  let [name] := l.args |
    invalid l.source.span "expected claim name using infer(branch);"
  let alt ← claimSubject model l 0 name
  let (recipe, hit) ← inferStep l name alt.branch.source hints
  let c : Certificate := ⟨l.label, ⟨l.source, #[]⟩, alt, recipe.evidence⟩
  return {provided := inputs.provided.push ⟨l.label, c, Terms.claim model.target c⟩,
          recipes := inputs.recipes.push ⟨l.label, recipe⟩,
          reused := if hit then inputs.reused.push l.label else inputs.reused}

private def resolveClaims (model : Model) (doc : Document) (borrow : Model → Line → Linking ResolvedClaim)
    (hints : Array Suggestion) : Linking Resolution := do
  let mut inputs : Resolution := {}
  for l in doc.steps do
    if l.suppliedClaim then
      if l.rule == "borrow" then
        inputs := {inputs with provided := inputs.provided.push (← borrow model l)}
      else
        inputs ← localCheck (inferred model l hints inputs)
      let some b := inputs.provided.back? | localCheck (invalid l.source.span "missing input")
      let branch := b.certificate.subject.name
      if model.certificates.any (·.subject.name == branch) ||
          inputs.provided.any (fun p => p.label != l.label && p.certificate.subject.name == branch) then
        localCheck (invalid l.source.span s!"duplicate evidence for {branch}")
  return inputs

/-- One elaborator serves standalone contracts, editor previews and projects.
    Only a project supplies a resolver for imported evidence. -/
def resolveAffine (doc : Document) (expected : Option Expectation)
    (borrow : Model → Line → Linking ResolvedClaim) (hints : Array Suggestion) :
    Linking (AffinePlan × Resolution) := do
  unless doc.profile == .affine do localCheck (denied doc.header.span "expected import affine")
  let model ← localCheck (readModel doc)
  if let some goal := expected then localCheck (checkModel doc model goal)
  let expanded ← localCheck (expand model doc)
  let inputs ← resolveClaims model expanded borrow hints
  let extra := inputs.provided.toList.map fun p => (p.label, p.certificate)
  let graph ← localCheck (proofPlan expanded)
  let rule := fun (step : Step) => match inputs.provided.find? (·.label == step.label) with
    | some supplied => .ok supplied.rule
    | none => specialized model expanded extra step
  let goal := Terms.goal (expected.getD model.target)
  let effective := {model with certificates := model.certificates ++ inputs.provided.map (·.certificate)}
  return (⟨effective, expanded, assemble goal rule graph⟩, inputs)

def prepareAffine (doc : Document) (expected : Expectation) : Checked AffinePlan := do
  let unavailable := fun (_ : Model) (l : Line) =>
    localCheck (invalid (l.source.pos 3) "borrow needs the project context, use entalith project")
  let (p, _) ← (resolveAffine doc (some expected) unavailable #[]).mapError (·.issue)
  return p

end Entalith.Language
