import language.Terms

namespace Entalith.Language
open Lean Audit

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

def prepareAffine (doc : Document) (expected : Expectation) : Checked AffinePlan := do
  unless doc.profile == .affine do denied doc.header.span "expected import affine"
  let model ← readModel doc
  checkModel doc model expected
  if let some l := doc.steps.find? (·.projectClaim) then
    invalid (l.source.pos 3) s!"{l.rule} needs the project context, use entalith project"
  let expanded ← expand model doc
  let plan ← proofPlan expanded
  return ⟨model, expanded, assemble (Terms.goal expected) (specialized model expanded []) plan⟩

end Entalith.Language
