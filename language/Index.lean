import language.Report

/- Navigation reads the same records as the strict parser. Recovery never
   constructs a Document or supplies an input to the proof assembler. -/
namespace Entalith.Language.Index
open Lean Audit

structure Header where
  plan : Bool := false
  profile : String := ""
  key : String := ""

def identify (rows : Array Row) : Header := Id.run do
  if let some first := rows[0]? then
    if let "target" :: rest := first.words then
      return {plan := true, profile := "reviewed", key := rest.headD ""}
  for r in rows do
    match r.words with
    | "import" :: "reviewed" :: rest => return {profile := "reviewed", key := rest.headD ""}
    | "import" :: p :: _ => return {profile := p}
    | _ => continue
  return {}

structure Symbol where
  name : String
  kind : String
  span : Span
  declaration : Span

private def describe (s : Symbol) : Json :=
  Json.mkObj [("name", toJson s.name), ("kind", toJson s.kind),
              ("span", location s.span), ("declaration", location s.declaration)]

private def resolves (role : String) (s : Symbol) : Bool :=
  if role == "proof" then ["claim", "bridge", "compose", "derive"].contains s.kind
  else role == s.kind

private def reference (symbols : Array Symbol) (row : Row) (pos : Nat) (role : String)
    (slot : Option Nat := none) : Json :=
  let name := row.words[pos]?.getD ""
  let found := symbols.filter fun s => s.name == name && resolves role s
  let target := if found.size == 1 then found[0]?.map (location ·.span) else none
  Json.mkObj [("name", toJson name), ("role", toJson role), ("index", toJson slot),
              ("span", location (row.pos pos)), ("definition", toJson target)]

private def proofForm (h : Header) (s : String) : Bool :=
  if h.plan then s == "derive" else ["claim", "bridge", "compose"].contains s

private def roleFor (h : Header) (row : Row) (slot : Nat) : String :=
  let rule := row.words[3]?.getD ""
  if row.words.head? == some "claim" then (dataRole h.profile rule slot).getD "proof" else "proof"

private def symbol? (h : Header) (row : Row) : Option Symbol := do
  let kind :: name :: _ := row.words | none
  if proofForm h kind then
    if !h.plan then discard (parseInstruction row).toOption
  else if h.plan then guard (kind == "target")
  else guard (blockForm kind || ["module", "contract"].contains kind)
  guard (ident name)
  return ⟨name, kind, row.pos 1, row.span⟩

/-- Each completion site names a grammatical role. Even a partial rule or
    unfinished argument list can be queried without guessing a proof. -/
private def site (row : Row) (after : Nat) (role : String) (index : Option Nat := none) : Json :=
  let start := (row.pos after).endColumn
  let stop := row.tokens[after+1]?.map fun t =>
    if ident t.text then t.span.endColumn else t.span.column
  Json.mkObj [("line", toJson row.span.line), ("from", toJson start), ("to", toJson stop),
              ("role", toJson role), ("index", toJson index)]

private def sites (h : Header) (row : Row) : Array Json := Id.run do
  let kind := row.words.headD ""
  if kind == "conclude" then return #[site row 0 "proof"]
  if kind == "import" then
    if row.words[1]? == some "reviewed" then return #[site row 1 "challenge"]
    return #[site row 0 "profile"]
  if kind == "target" && h.plan then return #[site row 0 "challenge"]
  if kind == "certificate" && row.words[2]? == some "for" then return #[site row 2 "branch"]
  if kind == "schedule" && row.words[2]? == some "for" then return #[site row 2 "candidates"]
  unless proofForm h kind && row.words[2]? == some "using" do return #[]
  let mut out := #[site row 2 "rule"]
  let mut index := 0
  for (t, i) in row.tokens.zipIdx do
    if t.text == "(" || t.text == "," then
      out := out.push (site row i (roleFor h row index) (some index))
      index := index + 1
  return out

/-- Recovery and completion share the block state. Send each menu once,
    including in a partial document that has no named declarations yet. -/
private def keywords (h : Header) : Json :=
  let blocks := blockProfiles.filterMap fun (word, profile) =>
    if h.profile == profile then some word else none
  let steps := if h.plan then ["derive", "conclude"] else
    match h.profile with
    | "affine" => ["claim", "bridge", "compose", "conclude"]
    | "wasm" => ["claim", "conclude"]
    | _ => ["claim", "compose", "conclude"]
  Json.mkObj [
    ("start", toJson ["module", "target"]), ("module", toJson ["import"]),
    ("import", toJson ["contract"]), ("body", toJson (blocks ++ steps)),
    ("steps", toJson steps), ("done", Json.arr #[]),
    ("profile", toJson ["reviewed", "affine", "wasm", "sampling", "codebook", "address"]),
    ("graph", toJson ["point", "row", "axis", "groups", "arc", "reps", "alternative", "both", "erasures"]),
    ("focus", toJson ["vertex"]),
    ("table", toJson ["map", "code", "read"]), ("filter", toJson ["witness"]),
    ("candidates", toJson ["world"]),
    ("schedule", toJson ["take", "cancel", "pause", "resume", "split", "witness", "narrow", "prune"]),
    ("trace", toJson ["call", "trap", "byte", "write", "grow", "pages"]),
    ("branch", toJson ["equation", "project", "observe"]),
    ("certificate", toJson ["witness", "mix"])]

def build (h : Header) (rows : Array Row) (compact : Bool := false) : Json := Id.run do
  let mut symbols : Array Symbol := #[]
  let mut refs := #[]
  let mut records := #[]
  let mut block := ""
  let mut phase := "body"
  for row in rows do
    let kind := row.words.headD ""
    let proof := proofForm h kind
    if proof || blockForm kind || ["conclude", "}"].contains kind then
      block := ""
    let inside := block
    if blockForm kind then block := kind
    if kind == "conclude" then phase := "done"
    if proof && phase == "body" then phase := "steps"
    let menu := if phase != "body" then phase else if block != "" then block else
      if !h.plan && ["module", "import"].contains kind then kind else phase
    let tokens := row.tokens.map fun t =>
      if compact then Json.arr #[toJson t.text, toJson t.span.column, toJson t.span.endColumn]
      else Json.mkObj [("text", toJson t.text), ("span", location t.span)]
    records := records.push (Json.mkObj [
      ("span", location row.span), ("block", toJson inside), ("proof", toJson proof),
      ("next", toJson menu),
      ("tokens", Json.arr tokens), ("sites", Json.arr (sites h row))])
    if proof then
      for (t, i) in row.tokens.zipIdx do
        if i ≥ 5 && i % 2 == 1 && ident t.text && row.words[4]? == some "(" then
          let slot := (i-5)/2
          refs := refs.push (reference symbols row i (roleFor h row slot) (some slot))
    else if kind == "conclude" && row.tokens.size > 1 then
      refs := refs.push (reference symbols row 1 "proof")
    else if kind == "certificate" && row.tokens.size > 3 && row.words[2]? == some "for" then
      refs := refs.push (reference symbols row 3 "branch")
    else if kind == "schedule" && row.tokens.size > 3 && row.words[2]? == some "for" then
      refs := refs.push (reference symbols row 3 "candidates")
    if let some s := symbol? h row then
      symbols := symbols.push s
  return Json.mkObj [("symbols", Json.arr (symbols.map describe)), ("references", Json.arr refs),
                     ("records", Json.arr records), ("keywords", keywords h)]

end Entalith.Language.Index
