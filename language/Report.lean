import language.Elaborate
import language.SamplingReport
import language.AffineReport

namespace Entalith.Language
open Lean Audit

-- A name in a hint is only a type match in the reviewer's rule table.
-- It supplies no proof and is never inserted into the derivation.
private def hint (env : Environment) (req : Request) (required : Judgment) : String := Id.run do
  let matchesType := req.review.rules.filterMap fun (alias, _) =>
    match registered env req.review ⟨0, "", alias, []⟩ with
    | .ok app => if app.conclusion.type == required.type then some alias else none
    | .error _ => none
  if matchesType.isEmpty then return s!"supply an earlier proof of {required.label}"
  return s!"try {String.intercalate " or " matchesType} to derive {required.label}"

private def remedy (env : Environment) (req : Request)
    (required : Judgment) (_slot : Option Nat) (result : Json) : Json := Id.run do
  return result.setObjVal! "hint" (toJson (hint env req required))

def annotate (env : Environment) (req : Request) (proof : Derivation)
    (report : Json) : Json := Id.run do
  let doc := proof.source
  let assembly := proof.assembly
  let mut result := report.setObjVal! "derivation" (trace doc assembly)
  match proof.interpretation with
  | .reviewed => pure ()
  | .affine m => return AffinePlan.annotate ⟨m, doc, assembly⟩ req.typesOnly report
  | .sampling m =>
    let packed := String.ofList (Nat.toDigits 16 m.image)
    let view := Json.mkObj [("target", toJson m.target), ("packed_hex", toJson packed)]
    result := result.setObjVal! "model" view
    let count := ((report.getObjValAs? (Array String) "checked").toOption.getD #[]).size
    if (assembly.steps.extract 0 count).any (·.step.rule == "calibrate") then
      let info := SamplingProfile.inspect doc m
      result := result.setObjVal! "sampling" (SamplingProfile.inspectView m info)
  | .wasm m =>
    let packed := String.ofList (Nat.toDigits 16 m.image)
    let view := Json.mkObj [("target", toJson m.target), ("packed_hex", toJson packed)]
    result := result.setObjVal! "model" view
  let diagnose := fun (line : Nat) => match proof.interpretation with
    | .affine _ => none
    | .sampling m => do
      let reason ← (report.getObjValAs? String "reason").toOption
      let step ← assembly.steps.find? fun (p : Audit.Proof) => p.app.conditions.any fun c =>
        c.line == line && c.detail == reason
      return SamplingProfile.diagnose doc m step.step.rule
    | .wasm m =>
      if (report.getObjValAs? String "reason").toOption == some Invocation.failure then
        some (Invocation.diagnose doc m)
      else none
    | .reviewed => none
  return explainIssue doc assembly result diagnose (remedy env req)

end Entalith.Language
