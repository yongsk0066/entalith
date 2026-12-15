import language.SamplingTerms

namespace Entalith.Language
open Lean Audit

/-- Exactly one independent interpretation and its well-typed data.
    In particular, image-backed claims cannot carry a second target. -/
inductive Subject where
  | reviewed (artifact : Option (List Nat))
  | affine (target : Expectation)
  | wasm (input : ImageInput Invocation.Target)
  | sampling (input : ImageInput SamplingProfile.Target)
  deriving FromJson, ToJson

/-- Only the independent challenge selects a module and a root type. -/
structure Request where
  review : Challenge
  plan : String
  subject : Subject
  typesOnly : Bool := false
  deriving FromJson, ToJson

def Request.artifact (r : Request) : Option (List Nat) :=
  match r.subject with
  | .reviewed bytes => bytes
  | _ => none

def Request.goal (r : Request) : Judgment :=
  match r.subject with
  | .sampling g => Terms.sampling g.target (Octets.pack g.image)
  | .wasm g => Terms.invocation g.target (Octets.pack g.image)
  | .affine expected => Terms.goal expected
  | .reviewed _ => named r.review.goal.toName

private def instruction (doc : Document) (step : Step) : Result Line := do
  let some l := doc.steps.find? (·.label == step.label) |
    throw ⟨.invalid, step.line, "missing source step"⟩
  return l

private def imported (env : Environment) (review : Challenge) (doc : Document)
    (step : Step) : Result Application := do
  let line ← instruction doc step
  let app ← registered env review step
  let form := if app.premises.isEmpty then "claim" else "compose"
  if line.form != form then
    throw ⟨.invalid, step.line, s!"{step.rule} requires a {form} step"⟩
  return app

private def evidenceFor (model : Model) (l : Line) : Option Certificate := do
  guard l.takesCertificate
  let [id] := l.args | none
  model.certificates.find? (·.name == id)

private def specialized (model : Model) (doc : Document) (step : Step) :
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
    let some cert := (doc.steps.find? (·.label == arg)).bind (evidenceFor model) |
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
private def expand (model : Model) (doc : Document) : Checked Document := do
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

inductive Interpretation where
  | reviewed
  | affine (model : Model)
  | wasm (model : Invocation.Model)
  | sampling (model : SamplingProfile.Model)

structure Derivation where
  source : Document
  assembly : Assembly
  interpretation : Interpretation

def elaborate (env : Environment) (req : Request) (doc : Document) : Checked Derivation := do
  match doc.profile, req.subject with
  | .reviewed key, .reviewed _ =>
    unless key == req.review.target do
      denied (doc.header.pos 2) s!"expected import reviewed {req.review.target}"
    let ["contract", _, "=", interpretation, ";"] := doc.contract.words |
      invalid doc.contract.span "expected the exact reviewed goal name"
    unless interpretation == req.review.goal do
      denied (doc.contract.pos 3) s!"expected interpretation {req.review.goal}"
    return ⟨doc, assemble req.goal (imported env req.review doc) (← proofPlan doc), .reviewed⟩
  | .affine, .affine expected =>
    let model ← readModel doc
    checkModel doc model expected
    let expanded ← expand model doc
    let plan ← proofPlan expanded
    return ⟨expanded, assemble req.goal (specialized model expanded) plan, .affine model⟩
  | .wasm, .wasm input =>
    let model ← Invocation.read doc input
    let plan ← proofPlan doc
    let rule := fun (step : Step) => .ok (Terms.execute model step.line)
    return ⟨doc, assemble req.goal rule plan, .wasm model⟩
  | .sampling, .sampling input =>
    let model ← SamplingProfile.read doc (some input)
    let plan ← proofPlan doc
    return ⟨doc, assemble req.goal (Terms.sampleRule model) plan, .sampling model⟩
  | _, .sampling _ => denied doc.header.span "expected import sampling"
  | _, .wasm _ => denied doc.header.span "expected import wasm"
  | _, .affine _ => denied doc.header.span "expected import affine"
  | _, .reviewed _ => denied doc.header.span s!"expected import reviewed {req.review.target}"

end Entalith.Language
