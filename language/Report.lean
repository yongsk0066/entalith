import language.Elaborate
import language.SamplingReport
import audit.Replay

namespace Entalith.Language
open Lean Audit

private def evidenceView (c : Certificate) : Json :=
  let fields := [("name", toJson c.name), ("for", toJson c.subject.name),
                 ("span", location c.block.header.span),
                 ("branch", toJson c.subject.branch.source.branch)]
  let factor := fun (stage : String) (value : Nat) (w : Observation.Witness) =>
    Json.mkObj (fields ++ [("stage", toJson stage), ("value", toJson value),
                           ("input", toJson w.input), ("mix", toJson w.mix), ("epoch", toJson w.epoch)])
  match c.evidence with
  | .projection value w => factor "projection" value w
  | .observation value w => factor "observation" value w
  | .contradiction epoch rows =>
    Json.mkObj (fields ++ [("stage", toJson "contradiction"), ("mix", toJson [rows]),
                           ("epoch", toJson epoch)])

def modelView (m : Model) : Json :=
  Json.mkObj [("target", toJson m.target), ("branches", toJson (m.subjects.map (·.name))),
              ("certificates", Json.arr (m.certificates.map evidenceView))]

private def trace (doc : Document) (assembly : Assembly) : Json :=
  Json.arr ((doc.steps.zip assembly.steps).map fun (l, proof) =>
    let inputs := (proof.app.premises.zip proof.step.args).map fun ((slot, ty), name) =>
      Json.mkObj [("slot", toJson slot), ("argument", toJson name), ("type", toJson ty.label)]
    Json.mkObj [
      ("span", location l.source.span), ("label", toJson l.label),
      ("generated", toJson (l.origin == .generated)),
      ("form", toJson l.form), ("rule", toJson l.rule), ("theorem", toJson proof.app.name.toString),
      ("arguments", toJson l.args), ("premises", Json.arr inputs.toArray),
      ("result", toJson proof.app.conclusion.label)])

/-- Walk forward through the declared data and proof edges. This describes
    the submitted plan, independent of the checked prefix in the report. -/
def affected (doc : Document) (line : Nat) : List String := Id.run do
  let mut names : List String := []
  for b in doc.blocks do
    if b.header.span.line == line || b.body.any (·.span.line == line) ||
        (["certificate", "schedule"].contains (b.header.words.headD "") &&
          (b.header.words[3]?.any (fun n => names.contains n))) then
      names := names ++ b.header.words[1]?.toList
  for l in doc.steps do
    if l.source.span.line == line || l.args.any (fun n => names.contains n) then
      names := names ++ [l.label]
  return names ++ doc.contract.words[1]?.toList

private def atSpan (r : Json) (s : Span) (impact : List String) : Json :=
  (r.setObjVal! "span" (location s)).setObjVal! "affected" (toJson impact)

def diagnostic (e : Diagnostic) (doc : Option Document := none) : Json :=
  let info := issueReport ⟨e.kind, e.span.line, e.detail⟩
  atSpan info e.span ((doc.map (affected · e.span.line)).getD [])

-- A name in a hint is only a type match in the reviewer's rule table.
-- It supplies no proof and is never inserted into the derivation.
private def hint (env : Environment) (req : Request) (required : Judgment) : String := Id.run do
  if let .affine _ := req.subject then
    if required.type.isAppOf ``Observation.Vacant then
      return s!"derive {required.label} using contradiction with a mix that yields 0 = 1"
    return s!"for {required.label}, supply a feasible witness and use observes or an observe bridge. For an impossible branch, prove a contradiction instead"
  let matchesType := req.review.rules.filterMap fun (alias, _) =>
    match registered env req.review ⟨0, "", alias, []⟩ with
    | .ok app => if app.conclusion.type == required.type then some alias else none
    | .error _ => none
  if matchesType.isEmpty then return s!"supply an earlier proof of {required.label}"
  return s!"try {String.intercalate " or " matchesType} to derive {required.label}"

private def diagnose {m n k : Nat} (c : Certificate) (value : Nat) (label : String)
    (s : Binary.System m n k) (w : Binary.Factor m n k) : Option (Span × String) := do
  if !Binary.same (Binary.mul s.a w.witness) s.b then
    let row ← c.block.body[0]?
    return (row.pos 1, s!"{c.name} witness does not satisfy the equations of {c.subject.name}")
  for i in List.finRange k do
    if !Binary.same (s.f i) (Binary.compose w.mix s.a i) then
      let row ← c.block.body[i.val + 1]?
      return (row.pos 1, s!"{c.name} mix does not reconstruct {label} row {i.val} of {c.subject.name}")
  if !Binary.same (s.output w.witness) (Observation.bits _ value) then
    return (c.block.header.pos 7, s!"{c.name} disagrees with the {label} of its witness")
  none

/-- This computation can change a diagnostic, never the verdict or proof.
    Completed steps are checked separately by the kernel. -/
private def inspectEvidence (target : Expectation) (c : Certificate) : Option (Span × String) := do
  let b := c.subject.branch
  match c.evidence with
  | .projection value w => diagnose c value "projection" b.source.system (w.data b.source)
  | .observation value w =>
    diagnose c value "observation" b.observed (w.data b.source b.view.rows.length)
  | .contradiction epoch rows =>
    guard (!Observation.refutes target.epoch target.width b epoch rows)
    let row ← c.block.body[0]?
    return (row.pos 1, s!"{c.name} mix must derive 0 = 1 from the equations of {c.subject.name}")

private def badEvidence (model : Model) (line : Nat) : Option (Span × String) := do
  let c ← model.certificates.find? (·.block.header.span.line == line)
  inspectEvidence model.target c

/-- Suggestions beyond the first gap do not participate in assembly.
    A diagnostic pass can flag a faulty row without extending the prefix. -/
private def laterIssues (model : Model) (gap : Nat) (typesOnly : Bool) : Array Json := Id.run do
  let g := model.target
  let mut issues := #[]
  for a in model.subjects.extract (gap + 1) model.subjects.size do
    let some c := model.certificates.find? (·.subject.name == a.name) |
      issues := issues.push (Json.mkObj [("span", location (a.block.header.pos 1)),
        ("reason", toJson s!"missing certificate for {a.name}")])
      continue
    if typesOnly then continue
    if let some (s, detail) := inspectEvidence g c then
      issues := issues.push (Json.mkObj [("span", location s), ("reason", toJson detail)])
    else if let .projection value _ := c.evidence then
      unless Observation.maps g.epoch g.width g.answer a.branch.source a.branch.view value do
        issues := issues.push (Json.mkObj [("span", location (c.block.header.pos 7)),
          ("reason", toJson s!"{a.name} does not map the certified value to the answer")])
  return issues

private def remedy (env : Environment) (req : Request) (proof : Derivation)
    (required : Judgment) (slot : Option Nat) (result : Json) : Json := Id.run do
  let fallback := result.setObjVal! "hint" (toJson (hint env req required))
  let .affine model := proof.interpretation | return fallback
  unless proof.source.steps.any (·.origin == .family) do return fallback
  let some gap := slot | return fallback
  let some a := model.subjects[gap]? | return fallback
  let help := s!"add a certificate for {a.name} before agree over branches. Supply a witness or prove a contradiction"
  let issues := laterIssues model gap req.typesOnly
  let report := result.setObjVal! "hint" (toJson help)
  return if issues.isEmpty then report else report.setObjVal! "advisories" (Json.arr issues)

def annotate (env : Environment) (req : Request) (proof : Derivation)
    (report : Json) : Json := Id.run do
  let doc := proof.source
  let assembly := proof.assembly
  let mut result := report.setObjVal! "derivation" (trace doc assembly)
  match proof.interpretation with
  | .reviewed => pure ()
  | .affine m => result := result.setObjVal! "model" (modelView m)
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
  let .ok line := report.getObjValAs? Nat "line" | return result
  if line == 0 then return result
  let diagnosis := match proof.interpretation with
    | .affine m => badEvidence m line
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
  if let some (evidence, reason) := diagnosis then
    result := (result.setObjVal! "reason" (toJson reason)).setObjVal! "line" (toJson evidence.line)
    return atSpan result evidence (affected doc evidence.line)
  let row := doc.row line
  let mut span := row.span
  if let some stop := assembly.obstacle then
    if stop.issue.line == line then
      span := row.pos 3
      if let some i := stop.argument then
        span := row.argumentSpan i
      if let some needed := stop.required then
        result := result.setObjVal! "required" (toJson needed.label)
        result := remedy env req proof needed stop.argument result
  return atSpan result span (affected doc line)

end Entalith.Language
