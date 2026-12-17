import language.AddressTerms
import language.ProjectDriver

namespace Entalith.Language.Addr
open Lean Audit Project

abbrev Witness := Address.Proof × Address.Proof

private def producer (doc : Document) (b : Block) (exports : Array String) :
    Checked (Linked Witness NoProposal) := do
  let g ← graph doc.contract b
  let w := (g.x, g.y)
  let data := Json.mkObj [("axes", toJson w), ("span", location b.header.span)]
  singleClaim doc g.name exports (premise g.data) (toJson g.data) #[data] w
    (certificate g b.header.span.line)

private def consumer (doc : Document) (b : Block) (expected : Address.Expectation)
    (prior : ModuleTable Witness) : Linking (Linked Witness NoProposal) := do
  let f ← localCheck (focus doc.contract b)
  let r := expected.request
  unless f.run == r.run && f.anchor == r.anchor && f.excess == r.excess &&
      f.query.fixed == expected.query.fixed do
    localCheck (denied doc.contract.span "run, anchor, bound or answer differs from independent question")
  unless f.query.vertex == expected.query.vertex do
    localCheck (denied b.header.span "vertex differs from independent question")
  let [l, last] := doc.steps.toList |
    localCheck (invalid doc.contract.span "expected a borrowed graph claim and a conclusion")
  let plan ← localCheck (proofPlan doc)
  let (_, app) ← borrow l prior (fun e _ => do
      unless e.subject == f.name do
        localCheck (invalid (l.source.argumentSpan 2) "expected this focus")
      return ((), premise r))
    fun e _ _ => s!"{e.provider}.{e.exported} proves a different graph request"
  unless last.form == "compose" && last.rule == "locate" && last.args == [l.label] do
    localCheck (invalid last.source.span s!"expected compose name using locate({l.label});")
  return localProof doc plan (goal expected) (toJson expected)
    [(l.label, app), (last.label, locate expected b.header.span.line)] #[] #[]

def link (doc : Document) (expected : Option Address.Expectation) (prior : ModuleTable Witness)
    (exports : Array String) (_ : Array (Offer NoProposal)) : Linking (Linked Witness NoProposal) := do
  unless doc.profile == .address do localCheck (denied doc.header.span "expected import address")
  let [block] := doc.blocks.toList |
    localCheck (invalid doc.contract.span "expected one graph or focus")
  match expected with
  | none => localCheck (producer doc block exports)
  | some target =>
    unless exports.isEmpty do localCheck (invalid doc.contract.span "only graphs can be exported")
    consumer doc block target prior

end Entalith.Language.Addr
