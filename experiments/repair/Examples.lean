import experiments.repair.Repair
import Lean.Data.Json

open Lean Entalith.Repair

/- Test adapter for concrete planner output. Its line classifier deliberately
   uses neither the analysis index nor the Python record classification. -/

private structure Replacement where
  start : Nat
  old : String
  new : String
  deriving FromJson

private structure Example where
  before : String
  after : String
  edits : List Replacement
  deriving FromJson

private def classify (s : String) : File := Id.run do
  let rows := (s.splitOn "\n").toArray
  let schedule := rows.any fun r => r.trimAscii.toString == "import sampling;"
  let mut inCert := false
  let mut out := #[]
  for i in [:rows.size] do
    let row := rows[i]!
    let word := ((row.replace "\t" " ").trimAscii.toString.splitOn " ").headD ""
    let editable := !schedule && (["claim", "compose", "bridge", "certificate"].contains word ||
      (inCert && ["mix", "witness", "}"].contains word))
    let beginList := ((row.splitOn "keep").headD "").length + 4
    let endList := ((row.splitOn ";").headD "").length
    if word == "certificate" then inCert := true
    if word == "}" then inCert := false
    let bytes := if i+1 < rows.size then row ++ "\n" else row
    for (c, j) in bytes.toList.zipIdx do
      let retained := schedule && word == "narrow" && beginList ≤ j && j < endList
      out := out.push (if editable || retained then Byte.evidence c.toNat else Byte.fixed c.toNat)
  return out.toList

private def agrees (e : Example) : Bool := Id.run do
  let mut next := 0
  let mut script := #[]
  for r in e.edits do
    if r.start < next then return false
    script := script.push (⟨r.start - next, r.old.toList.map Char.toNat,
      r.new.toList.map Char.toNat⟩ : Edit)
    next := r.start + r.old.utf8ByteSize
  let some ys := patch script.toList (classify e.before) | return false
  return decide (ys = classify e.after)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a test file")
  let cases : Array Example ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  for h : i in [:cases.size] do
    unless agrees cases[i] do throw (IO.userError s!"edit mismatch at example {i}")
  -- An attempted edit of an existing fixed byte and a new protected record both fail.
  if agrees ⟨"contract", "contractX", [⟨0, "contract", "contractX"⟩]⟩ ||
      agrees ⟨"claim x;", "contract y;\nclaim x;", [⟨0, "", "contract y;\n"⟩]⟩ then
    throw (IO.userError "accepted a context change")
  IO.println s!"Lean matched {cases.size} concrete proposals and rejected both context changes"
