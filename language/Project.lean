import language.AffineReport

/- Project operations extend the observation proof graph. They cannot change
   the branch parser, the independently chosen goal or the kernel policy. -/
namespace Entalith.Language.Project
open Lean Audit Infer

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

private def fromExport (model : Model) (l : Line) (prior : ModuleTable Recipe) :
    Linking ResolvedClaim := do
  let (cert, rule) ← borrow l prior (fun edge data => do
      let alt ← localCheck (claimSubject model l 2 edge.subject)
      let cert : Certificate := ⟨l.label, ⟨l.source, #[]⟩, alt, data.evidence⟩
      return (cert, Terms.raw cert data.value))
    fun edge data (cert : Certificate) =>
      let why := mismatch data.subject cert.subject.branch.source
      s!"{edge.provider}.{edge.exported} does not prove the projection of {cert.subject.name}, {why}"
  return ⟨l.label, cert, rule⟩

private def requestedExports (p : AffinePlan) (extra : List (String × Certificate))
    (labels : Array String) : Checked (Array Suggestion) := do
  let mut offers := #[]
  for label in labels do
    let some l := p.source.steps.find? (·.label == label) |
      invalid p.source.contract.span s!"missing export {label}"
    let some c := extra.lookup label <|> evidenceFor p.model l |
      invalid l.source.span s!"export {label} requires a projection claim"
    let .projection value w := c.evidence |
      invalid l.source.span s!"export {label} requires a projection claim"
    offers := offers.push (⟨label, ⟨c.subject.branch.source, value, w.input, w.mix⟩⟩ : Suggestion)
  return offers

/-- Resolve every use anew. Remove only its data arguments from the local
    premise graph. The original instruction stays in the derivation report. -/
def link (doc : Document) (expected : Option Expectation) (prior : ModuleTable Recipe)
    (exports : Array String) (hints : Array Suggestion) : Linking (Linked Recipe Recipe) := do
  let (p, inputs) ← resolveAffine doc expected (fun m l => fromExport m l prior) hints
  let extra := inputs.provided.toList.map fun c => (c.label, c.certificate)
  let goal := Terms.goal (expected.getD p.model.target)
  -- Preserve an assembly error before diagnosing an unavailable export.
  let offers ← if p.assembly.root.isOk then localCheck (requestedExports p extra exports) else pure #[]
  return ⟨goal, p.assembly, p.annotate false, offers, inputs.recipes, inputs.reused⟩

end Entalith.Language.Project
