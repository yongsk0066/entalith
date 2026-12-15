import audit.Plan
import Lean.Data.Json

/- ASCII, one declaration or block delimiter per line. No token sequence is
   ever interpreted as a command in the host language. -/
namespace Entalith.Language
open Audit

structure Span where
  line : Nat
  column : Nat
  endColumn : Nat
  deriving Inhabited, Repr

def location (span : Span) : Lean.Json :=
  Lean.Json.mkObj [("line", Lean.toJson span.line), ("column", Lean.toJson span.column),
                   ("end_column", Lean.toJson span.endColumn)]

structure Diagnostic where
  kind : Kind
  span : Span
  detail : String

abbrev Checked := Except Diagnostic

structure Token where
  text : String
  span : Span

structure Row where
  span : Span
  tokens : Array Token
  deriving Inhabited

def Row.words (r : Row) : List String := r.tokens.toList.map (·.text)

def Row.pos (r : Row) (i : Nat) : Span :=
  (r.tokens[i]?.map (·.span)).getD r.span

def invalid {α : Type} (s : Span) (message : String) : Checked α :=
  .error ⟨.invalid, s, message⟩

def denied {α : Type} (s : Span) (message : String) : Checked α :=
  .error ⟨.denied, s, message⟩

def checkName (r : Row) (i : Nat) (name : String) : Checked Unit := do
  unless ident name do invalid (r.pos i) "expected an ASCII name of at most 64 characters"

def natural (pos : Span) (s : String) (bound : Nat) : Checked Nat := do
  let some n := s.toNat? | invalid pos "expected a decimal natural number"
  unless s == toString n && n ≤ bound do
    invalid pos s!"expected canonical decimal notation in 0..{bound}"
  return n

private def word (c : Char) : Bool := c.isAlphanum || c == '_' || c == '.'

private def lex (n : Nat) (raw : String) (hasLF : Bool) : Checked (Option Row) := do
  if raw.utf8ByteSize > 512 then invalid ⟨n, 513, 514⟩ "line exceeds 512 bytes"
  let text := if hasLF then (raw.dropSuffix "\r").toString else raw
  for (c, i) in text.toList.zipIdx do
    unless c == '\t' || (32 ≤ c.toNat && c.toNat ≤ 126) do
      invalid ⟨n, i+1, i+2⟩ "expected ASCII, tab or line ending"
  if text.trimAscii.isEmpty || text.trimAscii.startsWith "--" then return none
  let mut start := 1
  let mut part := ""
  let mut tokens := #[]
  for (c, i) in (text.toList ++ [' ']).zipIdx do
    if word c then
      if part.isEmpty then start := i+1
      part := part.push c
    else
      unless part.isEmpty do
        tokens := tokens.push (⟨part, ⟨n, start, i+1⟩⟩ : Token)
        part := ""
      if c == ' ' || c == '\t' then continue
      unless "{}();,=".toList.contains c do
        invalid ⟨n, i+1, i+2⟩ s!"unexpected character {c}"
      tokens := tokens.push ⟨String.singleton c, ⟨n, i+1, i+2⟩⟩
  let some first := tokens[0]? | return none
  let some last := tokens.back? | return none
  return some ⟨⟨n, first.span.column, last.span.endColumn⟩, tokens⟩

structure Scan where
  rows : Array Row
  issues : Array Diagnostic

/-- A bad line is a recovery boundary for navigation only. The strict
    reader below always fails on the first issue, including in comments. -/
def scan (text : String) : Scan := Id.run do
  if text.utf8ByteSize > 16384 then
    return ⟨#[], #[⟨.invalid, ⟨1, 1, 2⟩, "source exceeds 16384 bytes"⟩]⟩
  let mut rows := #[]
  let mut issues := #[]
  let lines := text.splitOn "\n"
  let count := lines.length
  for (line, i) in lines.zipIdx do
    match lex (i+1) line (decide (i+1 < count)) with
    | .error e =>
      issues := issues.push e
      if issues.size ≥ 32 then break
    | .ok none => continue
    | .ok (some row) =>
      if rows.size ≥ 256 then
        issues := issues.push ⟨.invalid, row.span, "more than 256 records"⟩
        break
      rows := rows.push row
  return ⟨rows, issues⟩

def Scan.strict (s : Scan) : Checked (Array Row) := do
  if let some first := s.issues[0]? then throw first
  return s.rows

def tokenize (text : String) : Checked (Array Row) := (scan text).strict

end Entalith.Language
