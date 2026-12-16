import language.Syntax
import audit.Replay

/- Proof edges, spans and diagnostics shared by the data profiles. -/
namespace Entalith.Language
open Lean Audit

def trace (doc : Document) (assembly : Assembly) : Json :=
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

def atSpan (r : Json) (s : Span) (impact : List String) : Json :=
  (r.setObjVal! "span" (location s)).setObjVal! "affected" (toJson impact)

def diagnostic (e : Diagnostic) (doc : Option Document := none) : Json :=
  let info := issueReport ⟨e.kind, e.span.line, e.detail⟩
  atSpan info e.span ((doc.map (affected · e.span.line)).getD [])

def explainIssue (doc : Document) (assembly : Assembly) (base : Json)
    (diagnose : Nat → Option (Span × String))
    (suggest : Judgment → Option Nat → Json → Json) : Json := Id.run do
  let mut result := base
  let .ok line := base.getObjValAs? Nat "line" | return result
  if line == 0 then return result
  let diagnosis := diagnose line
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
        result := suggest needed stop.argument result
  return atSpan result span (affected doc line)

end Entalith.Language
