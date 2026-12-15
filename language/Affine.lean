import language.Syntax
import library.binary.View
import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Language
open Audit Observation Lean

-- The review-side decoder supplies numbers in positional order. The source
-- side below derives those numbers independently from bit-string tokens.
deriving instance BEq, FromJson, ToJson for Observation.Map
deriving instance BEq, FromJson, ToJson for Observation.Source
deriving instance BEq, FromJson, ToJson for Observation.Branch

structure Expectation where
  epoch : Nat
  width : Nat
  answer : Nat
  branches : List Branch
  deriving FromJson, ToJson, BEq

structure Alternative where
  name : String
  block : Block
  branch : Branch

/-- Refutations have no assignment or projected value. Keep them separate
    from the two forms of factor evidence all the way to term construction. -/
inductive Evidence where
  | projection (value : Nat) (witness : Witness)
  | observation (value : Nat) (witness : Witness)
  | contradiction (epoch rows : Nat)

structure Certificate where
  name : String
  block : Block
  subject : Alternative
  evidence : Evidence

def Certificate.vacant (c : Certificate) : Bool :=
  match c.evidence with
  | .contradiction .. => true
  | _ => false

def Certificate.rule (c : Certificate) : String :=
  if c.vacant then "contradiction" else "factor"

structure Model where
  target : Expectation
  subjects : Array Alternative
  certificates : Array Certificate

/-- Position zero is written first, consistently for rows, inputs, outputs
    and row combinations. An implicit width conversion is never performed. -/
def readBits (pos : Span) (s : String) (width : Nat) : Checked Nat := do
  unless s.length == width && width > 0 do
    invalid pos s!"expected {width} bits, received {s.length}"
  let mut value := 0
  for (c, i) in s.toList.zipIdx do
    if c == '1' then value := value + 2^i
    else if c != '0' then invalid pos "expected literal bits 0 or 1"
  return value

private def readMap (rows : Array Row) (context : Span) (kind : String)
    (inputs : Nat) : Checked Observation.Map := do
  if rows.isEmpty || rows.size > 16 then invalid context s!"expected 1..16 {kind} rows"
  let mut masks := #[]
  let mut offset := 0
  let op := if kind == "equation" then "=" else "xor"
  for row in rows do
    let [kw, mask, operator, bit, ";"] := row.words |
      invalid row.span s!"expected {kind} mask {op} bit;"
    if kw != kind || operator != op then invalid row.span s!"expected {kind} mask {op} bit;"
    let v ← readBits (row.pos 1) mask inputs
    let c ← readBits (row.pos 3) bit 1
    offset := offset + c * 2^masks.size
    masks := masks.push v
  return ⟨masks.toList, offset⟩

private def group (rows : Array Row) (kind : String) : Array Row × Array Row :=
  rows.toList.span (fun r => r.words.head? == some kind) |>.map List.toArray List.toArray

/-- Use the contract's epoch for a family of observations. An independent
    projection in a group has its own explicit epoch. -/
def readBranchSource (b : Block) (common : Option Nat) :
    Checked (String × Observation.Source × Array Row) := do
  let h := b.header
  let "branch" :: name :: "id" :: label :: "inputs" :: count :: tail := h.words |
    invalid h.span "expected branch name id number inputs width {"
  let epoch ← match common, tail with
    | some n, ["{"] => pure n
    | some _, _ => invalid h.span "expected branch name id number inputs width {"
    | none, ["at", stamp, "{"] => natural (h.pos 7) stamp 4294967295
    | none, _ => invalid h.span "expected branch name id number inputs width at epoch {"
  let key ← natural (h.pos 3) label 4294967295
  let inputs ← natural (h.pos 5) count 32
  if inputs == 0 then invalid (h.pos 5) "an input needs at least one bit"
  let (eqs, rest) := group b.body "equation"
  let (project, view) := group rest "project"
  let a ← readMap eqs h.span "equation" inputs
  let f ← readMap project h.span "project" inputs
  return (name, ⟨epoch, key, inputs, a.rows, a.offset, f⟩, view)

private def readBranch (b : Block) (epoch width : Nat) : Checked Alternative := do
  let h := b.header
  let (name, source, view) ← readBranchSource b (some epoch)
  let g ← readMap view h.span "observe" source.project.rows.length
  unless g.rows.length == width do
    invalid h.span s!"contract requires {width} observed bits, received {g.rows.length}"
  return ⟨name, b, ⟨source, g⟩⟩

private def readCertificate (b : Block) (subjects : Array Alternative) (target : Nat) :
    Checked Certificate := do
  let h := b.header
  let "certificate" :: name :: "for" :: subject :: "at" :: stamp :: kind := h.words |
    invalid h.span "expected certificate name for branch at epoch"
  let some alt := subjects.find? (·.name == subject) |
    invalid (h.pos 3) s!"unknown branch {subject}"
  let s := alt.branch.source
  let epoch ← natural (h.pos 5) stamp 4294967295
  if epoch != s.epoch then
    denied (h.pos 5) s!"certificate {name} belongs to epoch {epoch}, expected {s.epoch}"
  if kind == ["impossible", "{"] then
    if b.body.isEmpty then
      throw ⟨.pending, h.span, s!"{name} needs a contradiction row"⟩
    let [row] := b.body.toList | invalid h.span "expected exactly one contradiction row"
    let ["mix", mask, ";"] := row.words | invalid row.span "expected mix bits;"
    let rows ← readBits (row.pos 1) mask s.equations.length
    return ⟨name, b, alt, .contradiction epoch rows⟩
  let [verb, value, "{"] := kind |
    invalid h.span "expected gives bits, observes bits or impossible"
  let size ← match verb with
    | "gives" => pure s.project.rows.length
    | "observes" => pure alt.branch.view.rows.length
    | _ => invalid (h.pos 6) "choose gives for projected bits or observes for public bits"
  let answer ← readBits (h.pos 7) value size
  if verb == "observes" && answer != target then
    denied (h.pos 7) s!"{name} observes different bits from the contract"
  let row :: rest := b.body.toList |
    throw ⟨.pending, h.span, s!"{name} needs a feasible witness"⟩
  let ["witness", x, ";"] := row.words | invalid row.span "expected witness bits;"
  let input ← readBits (row.pos 1) x s.inputs
  let mut mix := #[]
  for r in rest do
    let ["mix", mask, ";"] := r.words | invalid r.span "expected mix bits;"
    mix := mix.push (← readBits (r.pos 1) mask s.equations.length)
  if mix.size < size then
    throw ⟨.pending, h.span, s!"{name} needs a mix row for output bit {mix.size}"⟩
  if mix.size > size then invalid h.span "too many mix rows"
  let w : Witness := ⟨epoch, s.branch, input, mix.toList⟩
  let ev := if verb == "gives" then Evidence.projection answer w else .observation answer w
  return ⟨name, b, alt, ev⟩

def Document.projectionGroup (doc : Document) : Bool :=
  doc.contract.words matches ["contract", _, "=", "projections", ";"]

def readModel (doc : Document) : Checked Model := do
  let c := doc.contract
  if doc.projectionGroup then invalid (c.pos 3) "projection groups need the project context, use entalith project"
  let ["contract", _, "=", "unique", "bits", output, "at", stamp, ";"] := c.words |
    invalid c.span "expected contract name = unique bits value at epoch;"
  let epoch ← natural (c.pos 7) stamp 4294967295
  if output.length > 16 then invalid (c.pos 5) "at most 16 observed bits"
  let answer ← readBits (c.pos 5) output output.length
  let mut subjects := #[]
  let mut certs := #[]
  for b in doc.blocks do
    if b.header.words.head? == some "branch" then
      unless certs.isEmpty do invalid b.header.span "branches must precede certificates"
      if subjects.size ≥ 8 then invalid b.header.span "at most eight branches"
      let alt ← readBranch b epoch output.length
      if subjects.any (fun a : Alternative => a.branch.source.branch == alt.branch.source.branch) then
        invalid (b.header.pos 3) "duplicate branch identifier"
      subjects := subjects.push alt
    else
      let cert ← readCertificate b subjects answer
      if certs.any (fun w : Certificate => w.subject.name == cert.subject.name) then
        invalid b.header.span s!"duplicate certificate for {cert.subject.name}"
      certs := certs.push cert
  if subjects.isEmpty then invalid c.span "a contract needs at least one branch"
  let target : Expectation := ⟨epoch, output.length, answer, subjects.toList.map (·.branch)⟩
  return ⟨target, subjects, certs⟩

private def compareRows (alt : Alternative) (kind label : String)
    (actual expected : Observation.Map) : Checked Unit := do
  unless actual.rows.length == expected.rows.length do
    denied alt.block.header.span s!"{alt.name} {label} row count differs from the goal"
  let records := alt.block.body.filter (·.words.head? == some kind)
  for ((x, y), i) in (actual.rows.zip expected.rows).zipIdx do
    let some row := records[i]? | invalid alt.block.header.span s!"missing {kind} row"
    if x != y then denied (row.pos 1) s!"{alt.name} {label} row {i} differs from the goal"
    if actual.offset.testBit i != expected.offset.testBit i then
      denied (row.pos 3) s!"{alt.name} {label} bit {i} differs from the goal"

/-- Compare all the semantic inputs, independently of the later proof.
    Source names and witnesses are deliberately absent from the challenge. -/
def checkModel (doc : Document) (model : Model) (expected : Expectation) : Checked Unit := do
  let c := doc.contract
  if model.target.epoch != expected.epoch then
    denied (c.pos 7) s!"expected epoch {expected.epoch}, received {model.target.epoch}"
  if model.target.answer != expected.answer || model.target.width != expected.width then
    denied (c.pos 5) "output differs from the independent goal"
  if model.subjects.size != expected.branches.length then
    denied c.span s!"expected {expected.branches.length} branches, received {model.subjects.size}"
  for (alt, b) in model.subjects.zip expected.branches.toArray do
    let h := alt.block.header
    let s := alt.branch.source
    if s.branch != b.source.branch then denied (h.pos 3) "branch identity or order differs from the goal"
    if s.inputs != b.source.inputs then denied (h.pos 5) "input width differs from the goal"
    compareRows alt "equation" "equation" ⟨s.equations, s.rhs⟩ ⟨b.source.equations, b.source.rhs⟩
    compareRows alt "project" "projection" s.project b.source.project
    compareRows alt "observe" "observation" alt.branch.view b.view
  unless model.target == expected do denied c.span "contract differs from the goal"

end Entalith.Language
