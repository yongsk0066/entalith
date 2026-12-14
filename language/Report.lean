import language.Elaborate
import audit.Replay

namespace Entalith.Language
open Lean Audit

private def location (span : Span) : Json :=
  Json.mkObj [("line", toJson span.line), ("column", toJson span.column),
              ("end_column", toJson span.endColumn)]

private def modelView (m : Model) : Json :=
  let certs := m.certificates.map fun c =>
    Json.mkObj [("name", toJson c.name), ("for", toJson c.subject.name),
                ("stage", toJson (if c.stage == .projection then "projection" else "observation")),
                ("span", location c.block.header.span), ("value", toJson c.value),
                ("input", toJson c.witness.input), ("mix", toJson c.witness.mix),
                ("branch", toJson c.witness.branch), ("epoch", toJson c.witness.epoch)]
  Json.mkObj [("target", toJson m.target), ("branches", toJson (m.subjects.map (·.name))),
              ("certificates", Json.arr certs)]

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
private def affected (doc : Document) (line : Nat) : List String := Id.run do
  let mut names : List String := []
  for b in doc.blocks do
    if b.header.span.line == line || b.body.any (·.span.line == line) ||
        (b.header.words.head? == some "certificate" &&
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
  if req.expected.isSome then
    return s!"derive {required.label} using observed bits or an observe bridge, then pass it to agree in branch order"
  let matchesType := req.review.rules.filterMap fun (alias, _) =>
    match registered env req.review ⟨0, "", alias, []⟩ with
    | .ok app => if app.conclusion.type == required.type then some alias else none
    | .error _ => none
  if matchesType.isEmpty then return s!"supply an earlier proof of {required.label}"
  return s!"rules returning {required.label} in this import: {String.intercalate ", " matchesType}"

private def diagnose {m n k : Nat} (c : Certificate) (label : String)
    (s : Binary.System m n k) (w : Binary.Factor m n k) : Option (Span × String) := do
  if !Binary.same (Binary.mul s.a w.witness) s.b then
    let row ← c.block.body[0]?
    return (row.pos 1, s!"{c.name} witness does not satisfy the equations of {c.subject.name}")
  for i in List.finRange k do
    if !Binary.same (s.f i) (Binary.compose w.mix s.a i) then
      let row ← c.block.body[i.val + 1]?
      return (row.pos 1, s!"{c.name} mix does not reconstruct {label} row {i.val} of {c.subject.name}")
  if !Binary.same (s.output w.witness) (Observation.bits _ c.value) then
    return (c.block.header.pos 7, s!"{c.name} disagrees with the {label} of its witness")
  none

/-- Refine the location only after kernel conversion has refused evidence.
    This computation can change a diagnostic, never the verdict or proof. -/
private def badEvidence (model : Model) (line : Nat) : Option (Span × String) := do
  let c ← model.certificates.find? (·.block.header.span.line == line)
  let b := c.subject.branch
  match c.stage with
  | .projection => diagnose c "projection" b.source.system (c.witness.data b.source)
  | .observation => diagnose c "observation" b.observed (c.witness.data b.source b.view.rows.length)

def annotate (env : Environment) (req : Request) (proof : Derivation)
    (report : Json) : Json := Id.run do
  let doc := proof.source
  let assembly := proof.assembly
  let mut result := report.setObjVal! "derivation" (trace doc assembly)
  if let some model := proof.model then result := result.setObjVal! "model" (modelView model)
  let .ok line := report.getObjValAs? Nat "line" | return result
  if line == 0 then return result
  if let some (evidence, reason) := proof.model.bind (badEvidence · line) then
    result := (result.setObjVal! "reason" (toJson reason)).setObjVal! "line" (toJson evidence.line)
    return atSpan result evidence (affected doc evidence.line)
  let row := doc.row line
  let mut span := row.span
  if let some stop := assembly.obstacle then
    if stop.issue.line == line then
      span := row.pos 3
      if let some i := stop.argument then
        -- Highlight the mismatched argument or the closing delimiter.
        let isBare := row.tokens.size == 5
        span := row.pos (if isBare then 4 else min (5 + 2*i) (row.tokens.size - 2))
      if let some needed := stop.required then
        result := (result.setObjVal! "required" (toJson needed.label)).setObjVal!
          "hint" (toJson (hint env req needed))
  return atSpan result span (affected doc line)

end Entalith.Language
