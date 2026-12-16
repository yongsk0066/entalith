import language.AffineProof
import language.SourceReport

namespace Entalith.Language
open Lean Audit

/-- The isolated drivers expose the actual import and the head used by Terms.goal. -/
def observationLibrary := `library.binary.View

def observationProfile : Json := Json.mkObj [
  ("library", toJson observationLibrary.toString),
  ("goal", toJson Terms.observationContract.toString)]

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

def badEvidence (model : Model) (line : Nat) : Option (Span × String) := do
  let c ← model.certificates.find? (·.block.header.span.line == line)
  inspectEvidence model.target c

/-- Suggestions beyond the first gap do not participate in assembly.
    A diagnostic pass can flag a faulty row without extending the prefix. -/
def laterIssues (model : Model) (gap : Nat) (typesOnly : Bool) : Array Json := Id.run do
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

def affineHint (required : Judgment) : String := Id.run do
  if required.type.isAppOf ``Observation.Vacant then
    return s!"derive {required.label} using contradiction with a mix that yields 0 = 1"
  return s!"for {required.label}, supply a feasible witness and use observes or an observe bridge. For an impossible branch, prove a contradiction instead"

def affineHelp (doc : Document) (model : Model) (typesOnly : Bool)
    (required : Judgment) (slot : Option Nat) (result : Json) : Json := Id.run do
  let fallback := result.setObjVal! "hint" (toJson (affineHint required))
  unless doc.steps.any (·.origin == .family) do return fallback
  let some gap := slot | return fallback
  let some a := model.subjects[gap]? | return fallback
  let help := s!"add a certificate for {a.name} before agree over branches. Supply a witness or prove a contradiction"
  let issues := laterIssues model gap typesOnly
  let report := result.setObjVal! "hint" (toJson help)
  return if issues.isEmpty then report else report.setObjVal! "advisories" (Json.arr issues)

def AffinePlan.annotate (p : AffinePlan) (typesOnly : Bool) (report : Json) : Json :=
  let base := (report.setObjVal! "derivation" (trace p.source p.assembly)).setObjVal!
    "model" (modelView p.model)
  explainIssue p.source p.assembly base (badEvidence p.model) (affineHelp p.source p.model typesOnly)

end Entalith.Language
