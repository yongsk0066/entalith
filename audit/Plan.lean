import Std

/- Experimental plan grammar. Candidate bytes never reach the Lean elaborator.
   Each record occupies a line. Backward references make cycles unrepresentable. -/
namespace Entalith.Audit

inductive Kind where
  | invalid | pending | denied
  deriving Repr

structure Issue where
  kind : Kind
  line : Nat
  detail : String
  deriving Repr

abbrev Result := Except Issue

structure Step where
  line : Nat
  label : String
  rule : String
  args : List String

structure Plan where
  steps : Array Step
  conclusion : String
  line : Nat

def ident (s : String) : Bool :=
  !s.isEmpty && s.length ≤ 64 && s.toList.head?.any Char.isAlpha &&
    s.toList.all fun c => c.isAlphanum || c == '_'

private def tokens (line : String) : List String :=
  let spaced := ["(", ")", ",", ";"].foldl (fun s c => s.replace c (" " ++ c ++ " ")) line
  ((spaced.replace "\t" " ").splitOn " ").filter (· != "")

private def tailArgs : List String → Option (List String)
  | [")", ";"] => some []
  | "," :: x :: rest => if ident x then (tailArgs rest).map (x :: ·) else none
  | _ => none

def arguments : List String → Option (List String)
  | [";"] => some []
  | "(" :: x :: rest => if ident x then (tailArgs rest).map (x :: ·) else none
  | _ => none

/-- Common structural gate for the original plan reader and the typed frontend. -/
def finish (steps : Array Step) (name : String) (line : Nat) : Result Plan := do
  -- One connected derivation. Even a valid disconnected proof cannot mask a gap.
  let mut needed := [name]
  for step in steps.reverse do
    unless needed.contains step.label do
      throw ⟨.invalid, step.line, s!"unreachable step {step.label}"⟩
    needed := step.args ++ needed
  return ⟨steps, name, line⟩

def parse (expected text : String) : Result Plan := do
  if text.utf8ByteSize > 16384 then throw ⟨.invalid, 0, "plan exceeds 16384 bytes"⟩
  let mut target := false
  let mut steps := #[]
  let mut root := none
  let mut previous : List String := []
  for (raw, idx) in (text.splitOn "\n").zipIdx do
    let line := idx + 1
    if raw.utf8ByteSize > 512 then throw ⟨.invalid, line, "line exceeds 512 bytes"⟩
    unless raw.toList.all (fun c => c == '\t' || c == '\r' || (32 ≤ c.toNat && c.toNat ≤ 126)) do
      throw ⟨.invalid, line, "expected ASCII plan"⟩
    let s := raw.trimAscii.toString
    if s.isEmpty || s.startsWith "--" then continue
    if root.isSome then throw ⟨.invalid, line, "trailing statement after conclusion"⟩
    match tokens s with
    | ["target", id, ";"] =>
      if target || !ident id then throw ⟨.invalid, line, "invalid or duplicate target"⟩
      if id != expected then throw ⟨.denied, line, s!"expected target {expected}, received {id}"⟩
      target := true
    | "derive" :: label :: "using" :: rule :: rest =>
      unless target do throw ⟨.invalid, line, "expected target first"⟩
      if steps.size ≥ 64 then throw ⟨.invalid, line, "plan exceeds 64 steps"⟩
      if !ident label || !ident rule || previous.contains label then
        throw ⟨.invalid, line, "invalid name or duplicate step"⟩
      let some args := arguments rest | throw ⟨.invalid, line, "malformed rule arguments"⟩
      for arg in args do
        unless previous.contains arg do
          throw ⟨.invalid, line, s!"{label} needs earlier step {arg}"⟩
      steps := steps.push (⟨line, label, rule, args⟩ : Step)
      previous := label :: previous
    | ["conclude", name, ";"] =>
      unless previous.contains name do throw ⟨.invalid, line, s!"unknown conclusion {name}"⟩
      root := some (name, line)
    | _ => throw ⟨.invalid, line, "expected target, derive or conclude"⟩
  if steps.isEmpty then throw ⟨.pending, 0, "no derivation for the reviewed goal"⟩
  let some (name, line) := root | throw ⟨.pending, 0, "missing conclusion"⟩
  finish steps name line

end Entalith.Audit
