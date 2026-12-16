import language.CodebookTerms
import language.ProjectDriver

namespace Entalith.Language.Book
open Lean Audit Codebook Project

private def octet (r : Row) (i : Nat) (s : String) := natural (r.pos i) s 255

private def packed (r : Row) (i : Nat) (s : String) (width : Nat) : Checked Nat :=
  (word s width).mapError fun msg => ⟨.invalid, r.pos i, msg⟩

private def chunkRows (b : Block) (start : Nat) (kind : String) (width : Nat) :
    Checked (List Nat) := do
  let mut chunks := #[]
  for i in [0:16] do
    let some r := b.body[start+i]? | invalid b.header.span s!"missing {kind} chunk {i}"
    let [k, ix, text, ";"] := r.words | invalid r.span s!"expected {kind} index hex;"
    unless k == kind && ix == toString i do invalid r.span s!"expected {kind} chunk {i}"
    chunks := chunks.push (← packed r 2 text (16 * width))
  return chunks.toList

private def sourceTable (c : Row) (b : Block) : Checked Table := do
  let [_, _, _, "encoding", stride, "at", stamp, ";"] := c.words |
    invalid c.span "expected encoding width at epoch;"
  let width ← natural (c.pos 4) stride 7
  if width == 0 then invalid (c.pos 4) "expected code width 1..7"
  let epoch ← natural (c.pos 6) stamp 4294967295
  if let some r := b.body[48]? then invalid r.span "unexpected record after last read chunk"
  return ⟨epoch, width, ← chunkRows b 0 "map" 1,
    ← chunkRows b 16 "code" width, ← chunkRows b 32 "read" (width + 1)⟩

private def linked (doc : Document) (plan : Plan) (target : Judgment) (model : Json)
    (rules : List (String × Application)) (offers : Array (Offer Table))
    (evidence : Array Json) : Linked Table :=
  let rule := fun (step : Step) => match rules.lookup step.label with
    | some app => .ok app
    | none => .error ⟨.invalid, step.line, "unknown codebook step"⟩
  let assembly := assemble target rule plan
  let report := fun (base : Json) =>
    let detail := Json.mkObj [("target", model), ("certificates", Json.arr evidence)]
    let info := ((base.setObjVal! "model" detail).setObjVal! "derivation" (trace doc assembly))
    explainIssue doc assembly info (fun _ => none) (fun _ _ r => r)
  ⟨target, assembly, report, offers, #[], #[]⟩

private def producer (doc : Document) (b : Block) (exports : Array String) :
    Checked (Linked Table) := do
  let ["table", name, "{"] := b.header.words |
    invalid b.header.span "expected table name {"
  let table ← sourceTable doc.contract b
  let [l] := doc.steps.toList | invalid doc.contract.span "expected one table claim"
  unless l.form == "claim" && l.rule == "certify" && l.args == [name] do
    invalid l.source.span s!"expected claim name using certify({name});"
  let plan ← proofPlan doc
  let offers ← exports.mapM fun label => do
    unless l.label == label do invalid doc.contract.span s!"missing export {label}"
    pure (⟨label, table⟩ : Offer Table)
  return linked doc plan (premise table) (toJson table)
    [(l.label, certificate table l.source.span.line)] offers #[]

private structure Reading where
  name : String
  target : Expectation
  witness : Row
  first : Nat
  other : Option Nat

private def reading (c : Row) (b : Block) (t : Table) : Checked Reading := do
  let ["filter", name, "mask", m, "value", v, "{"] := b.header.words |
    invalid b.header.span "expected filter name mask hex value hex {"
  let mask ← packed b.header 3 m t.width
  let retained ← packed b.header 5 v t.width
  unless mask &&& retained == retained do invalid (b.header.pos 5) "value exceeds mask"
  let [w] := b.body.toList | invalid b.header.span "expected one witness declaration"
  let (answer, p, stamp, ix, first, other) ← match c.words, w.words with
    | [_, _, _, "unique", n, "under", bits, "at", e, ";"], ["witness", a, ";"] => do
      pure (some (← octet c 4 n), bits, e, 6, ← octet w 1 a, none)
    | [_, _, _, "conflict", "under", bits, "at", e, ";"], ["witness", a, d, ";"] => do
      pure (none, bits, e, 5, ← octet w 1 a, some (← octet w 2 d))
    | _, _ => invalid c.span "expected unique with one witness or conflict with two"
  let epoch ← natural (c.pos (ix + 2)) stamp 4294967295
  unless epoch == t.epoch do denied (c.pos (ix + 2)) "epoch differs from independent table"
  let query : Query := ⟨mask, retained, ← octet c ix p, answer⟩
  return ⟨name, ⟨t, query⟩, w, first, other⟩

private def consumer (doc : Document) (b : Block) (expected : Expectation)
    (prior : ModuleTable Table) : Linking (Linked Table) := do
  let r ← localCheck (reading doc.contract b expected.table)
  if (goal r.target).type != (goal expected).type then
    localCheck (denied doc.contract.span "masked reading differs from independent question")
  let [l, last] := doc.steps.toList |
    localCheck (invalid doc.contract.span "expected a borrowed table claim and a conclusion")
  let plan ← localCheck (proofPlan doc)
  let (_, app) ← borrow l prior (fun e _ => do
      unless e.subject == r.name do
        localCheck (invalid (l.source.argumentSpan 2) "expected this filter")
      return ((), premise expected.table))
    fun e _ _ => s!"{e.provider}.{e.exported} proves a different table"
  let rule := if r.other.isSome then "refute" else "recover"
  unless last.form == "compose" && last.rule == rule && last.args == [l.label] do
    localCheck (invalid last.source.span s!"expected compose name using {rule}({l.label});")
  let result := decideReading r.target r.witness.span.line r.first r.other
  let evidence := Json.mkObj [("filter", toJson r.name), ("span", location r.witness.span),
    ("witness", toJson (r.first :: r.other.toList))]
  return linked doc plan (goal expected) (toJson r.target)
    [(l.label, app), (last.label, result)] #[] #[evidence]

def link (doc : Document) (expected : Option Expectation) (prior : ModuleTable Table)
    (exports : Array String) (hints : Array (Offer Table)) : Linking (Linked Table) := do
  unless doc.profile == .codebook do localCheck (denied doc.header.span "expected import codebook")
  unless hints.isEmpty do localCheck (invalid doc.contract.span "codebooks take no proposals")
  let [block] := doc.blocks.toList |
    localCheck (invalid doc.contract.span "expected one table or filter")
  match expected with
  | none => localCheck (producer doc block exports)
  | some target =>
    unless exports.isEmpty do localCheck (invalid doc.contract.span "only tables can be exported")
    consumer doc block target prior

end Entalith.Language.Book
