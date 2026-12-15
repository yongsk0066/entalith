import language.AffineProof
import language.InvocationTerms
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

private def imported (env : Environment) (review : Challenge) (doc : Document)
    (step : Step) : Result Application := do
  let line ← instruction doc step
  let app ← registered env review step
  let form := if app.premises.isEmpty then "claim" else "compose"
  if line.form != form then
    throw ⟨.invalid, step.line, s!"{step.rule} requires a {form} step"⟩
  return app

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
    let p ← prepareAffine doc expected
    return ⟨p.source, p.assembly, .affine p.model⟩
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
