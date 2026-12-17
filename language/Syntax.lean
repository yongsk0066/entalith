import language.Source

namespace Entalith.Language
open Audit

inductive Profile where
  | affine
  | wasm
  | sampling
  | codebook
  | address
  | reviewed (key : String)
  deriving BEq

def Profile.tag : Profile → String
  | .reviewed _ => "reviewed"
  | .affine => "affine"
  | .wasm => "wasm"
  | .sampling => "sampling"
  | .codebook => "codebook"
  | .address => "address"

/-- Only these forms can open a data block, before the first proof step. -/
def blockProfiles : List (String × String) :=
  [("branch", "affine"), ("certificate", "affine"), ("trace", "wasm"),
   ("candidates", "sampling"), ("schedule", "sampling"),
   ("table", "codebook"), ("filter", "codebook"), ("graph", "address"), ("focus", "address")]

def blockForm (word : String) : Bool :=
  (blockProfiles.lookup word).isSome

private def claimInputs : String → List String
  | "infer" => ["branch"]
  | "borrow" => ["provider", "export", "branch"]
  | _ => []

/-- The proof reader and navigation index agree on non-premise arguments. -/
def dataRole : String → String → Nat → Option String
  | "affine", "factor", _ | "affine", "contradiction", _ => some "certificate"
  | "affine", rule, slot => (claimInputs rule)[slot]?
  | "codebook", "certify", _ => some "table"
  | "codebook", "borrow", slot => (["provider", "export", "filter"] : List String)[slot]?
  | "address", "certify", _ => some "graph"
  | "address", "borrow", slot => (["provider", "export", "focus"] : List String)[slot]?
  | "wasm", "execute", _ => some "trace"
  | "sampling", "calibrate", _ => some "candidates"
  | "sampling", "dispatch", _ => some "schedule"
  | _, _, _ => none

structure Block where
  header : Row
  body : Array Row := #[]

inductive Origin where
  | written
  | family
  | generated
  deriving BEq

structure Line where
  source : Row
  form : String
  label : String
  rule : String
  args : List String
  origin : Origin

def Line.suppliedClaim (l : Line) : Bool :=
  l.form == "claim" && !(claimInputs l.rule).isEmpty

structure Document where
  moduleRow : Row
  name : String
  profile : Profile
  header : Row
  contract : Row
  blocks : Array Block
  steps : Array Line
  conclusion : Option Row

def Document.row (d : Document) (line : Nat) : Row := Id.run do
  if line == d.moduleRow.span.line then return d.moduleRow
  if line == d.header.span.line then return d.header
  for b in d.blocks do
    if b.header.span.line == line then return b.header
    for r in b.body do
      if r.span.line == line then return r
  for l in d.steps do
    if l.source.span.line == line then return l.source
  if let some r := d.conclusion then
    if r.span.line == line then return r
  return d.contract

def parseInstruction (r : Row) : Checked Line := do
  let form :: label :: "using" :: rule :: rest := r.words |
    invalid r.span "expected claim, bridge, compose or conclude"
  unless ["claim", "bridge", "compose"].contains form do
    invalid (r.pos 0) "expected claim, bridge or compose"
  checkName r 1 label
  checkName r 3 rule
  if rest == ["over", "branches", ";"] then
    unless form == "compose" && rule == "agree" do
      invalid (r.pos 3) "only agree can range over branches"
    return ⟨r, form, label, rule, [], .family⟩
  let some args := arguments rest | invalid (r.pos 4) "malformed rule arguments"
  return ⟨r, form, label, rule, args, .written⟩

def parseRows (rows : Array Row) : Checked Document := do
  let some m := rows[0]? | invalid ⟨1, 1, 1⟩ "expected module name;"
  let ["module", name, ";"] := m.words | invalid m.span "expected module name;"
  checkName m 1 name
  let some h := rows[1]? | invalid m.span "missing import"
  let profile ← match h.words with
    | ["import", "affine", ";"] => pure Profile.affine
    | ["import", "wasm", ";"] => pure Profile.wasm
    | ["import", "sampling", ";"] => pure Profile.sampling
    | ["import", "codebook", ";"] => pure Profile.codebook
    | ["import", "address", ";"] => pure Profile.address
    | ["import", "reviewed", key, ";"] => do
      checkName h 2 key
      pure (Profile.reviewed key)
    | _ => invalid h.span "expected import affine, wasm, sampling, codebook, address or reviewed name"
  let some contract := rows[2]? | invalid h.span "missing contract"
  let "contract" :: title :: "=" :: _ := contract.words |
    invalid contract.span "expected a contract with an explicit interpretation"
  checkName contract 1 title
  let mut blocks := #[]
  let mut current : Option Block := none
  let mut steps := #[]
  let mut conclusion := none
  let mut defined := [title]
  for r in rows.extract 3 rows.size do
    if conclusion.isSome then invalid r.span "trailing declaration after conclusion"
    if let some b := current then
      if r.words == ["}"] then
        blocks := blocks.push b
        current := none
      else
        if r.words.contains "{" then invalid r.span "nested or unclosed declaration"
        current := some {b with body := b.body.push r}
      continue
    match r.words with
    | ["conclude", id, ";"] =>
      checkName r 1 id
      conclusion := some r
    | "conclude" :: _ => invalid r.span "expected conclude name;"
    | first :: label :: rest =>
      unless blockForm first || ["claim", "bridge", "compose"].contains first do
        invalid (r.pos 0) "expected a declaration, proof step or conclusion"
      checkName r 1 label
      if defined.contains label then invalid (r.pos 1) s!"duplicate name {label}"
      defined := label :: defined
      if let some required := blockProfiles.lookup first then
        unless profile.tag == required && steps.isEmpty do
          if required == "affine" then
            invalid (r.pos 0) "affine declarations must precede all steps"
          invalid (r.pos 0) s!"{first} requires import {required} and must precede all steps"
        unless rest.getLast? == some "{" do invalid r.span "expected opening brace"
        current := some {header := r}
      else
        if steps.size ≥ 64 then invalid r.span "more than 64 proof steps"
        let l ← parseInstruction r
        if l.origin == .family && profile != .affine then
          invalid (r.pos 4) "over branches requires the affine import"
        steps := steps.push l
    | _ => invalid r.span "unexpected record"
  if let some b := current then invalid b.header.span "unclosed declaration"
  return ⟨m, name, profile, h, contract, blocks, steps, conclusion⟩

def parseDocument (text : String) : Checked Document := tokenize text >>= parseRows

/-- The first missing argument points to the closing delimiter. -/
def Row.argumentSpan (row : Row) (i : Nat) : Span :=
  row.pos (if row.tokens.size == 5 then 4 else min (5 + 2*i) (row.tokens.size - 2))

def Line.takesCertificate (l : Line) : Bool :=
  l.form == "claim" && (l.rule == "factor" || l.rule == "contradiction")

/-- Proof arguments have their own namespace. Remove certificate and trace
    arguments before checking the shared proof graph. -/
def proofPlan (d : Document) : Checked Plan := do
  let mut names := []
  let mut steps := #[]
  for l in d.steps do
    let dataArg := l.form == "claim" && (dataRole d.profile.tag l.rule 0).isSome
    let args := if dataArg then [] else l.args
    for (arg, i) in args.zipIdx do
      unless names.contains arg do
        invalid (l.source.pos (5 + 2*i)) s!"{l.label} needs earlier proof {arg}"
    names := l.label :: names
    steps := steps.push (⟨l.source.span.line, l.label, l.rule, args⟩ : Step)
  let some root := d.conclusion |
    throw ⟨.pending, ((d.steps.back?.map (·.source)).getD d.contract).span, "missing conclusion"⟩
  let some label := root.words[1]? | invalid root.span "missing conclusion name"
  unless names.contains label do invalid (root.pos 1) s!"unknown conclusion {label}"
  match finish steps label root.span.line with
  | .error issue => throw ⟨issue.kind, (d.row issue.line).span, issue.detail⟩
  | .ok plan => return plan

end Entalith.Language
