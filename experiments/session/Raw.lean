import language.Affine

/- Independent observation-goal decoder. Its only input is a byte string.
   Share the target data types with the language, never its source parser. -/
namespace RawGoal
open Lean Entalith.Observation Entalith.Language

abbrev Result := Except String

/-- Check the lexical constraints before JSON numbers lose their notation.
    Lean's pinned JSON parser checks duplicate keys after unescaping. -/
private def syntaxCheck (data : ByteArray) : Result String := do
  if data.size > 65536 || data.data.any (· > 127) then throw "size or encoding"
  let some text := String.fromUTF8? data | throw "encoding"
  let mut quoted := false
  let mut escaped := false
  let mut depth := 0
  let mut digits := 0
  for c in text.toList do
    if quoted then
      if escaped then escaped := false
      else if c == '\\' then escaped := true
      else if c == '"' then quoted := false
    else
      if c == '"' then quoted := true
      if c == '[' || c == '{' then depth := depth + 1
      if c == ']' || c == '}' then depth := depth - 1
      if depth > 4 then throw "nesting"
      digits := if c.isDigit then digits + 1 else 0
      if digits > 10 || c == '.' || c == 'e' || c == 'E' then throw "integer notation"
  return text

private def natural (obj : Json) (key : String) (lo := 0) (hi := 4294967295) : Result Nat := do
  let n ← (← obj.getObjVal? key).getNat?
  unless lo ≤ n && n ≤ hi do throw key
  return n

private def mask (s : String) (width : Nat) : Result Nat := do
  unless s.length == width do throw "mask length"
  let mut n := 0
  for c in s.toList.reverse do
    unless c == '1' || c == '0' do throw "bit"
    n := 2*n + (if c == '1' then 1 else 0)
  return n

private def matrix (obj : Json) (rows offset : String) (inputs : Nat) :
    Result Entalith.Observation.Map := do
  let a ← (← obj.getObjVal? rows).getArr?
  unless 1 ≤ a.size && a.size ≤ 16 do throw rows
  let values ← a.toList.mapM fun j => do mask (← j.getStr?) inputs
  let value ← mask (← (← obj.getObjVal? offset).getStr?) a.size
  return ⟨values, value⟩

def read (data : ByteArray) : Result (String × Expectation) := do
  let obj ← Json.parse (← syntaxCheck data)
  unless (← obj.getObj?).size == 4 &&
      (← obj.getObjVal? "format") == .str "entalith.observation/1" do throw "format"
  let epoch ← natural obj "epoch"
  let s ← (← obj.getObjVal? "answer").getStr?
  unless 1 ≤ s.length && s.length ≤ 16 do throw "answer"
  let answer ← mask s s.length
  let rows ← (← obj.getObjVal? "branches").getArr?
  unless 1 ≤ rows.size && rows.size ≤ 8 do throw "branches"
  let mut total := 5
  let mut branches : Array Branch := #[]
  for b in rows do
    unless (← b.getObj?).size == 8 do throw "branch fields"
    let id ← natural b "id"
    if branches.any (·.source.branch == id) then throw "duplicate branch"
    let inputs ← natural b "inputs" 1 32
    let eq ← matrix b "equations" "rhs" inputs
    let proj ← matrix b "project" "offset" inputs
    let view ← matrix b "observe" "bias" proj.rows.length
    unless view.rows.length == s.length do throw "output width"
    total := total + 5 + eq.rows.length + proj.rows.length + 2*view.rows.length
    if total > 256 then throw "records"
    branches := branches.push ⟨⟨epoch, id, inputs, eq.rows, eq.offset, proj⟩, view⟩
  return (obj.compress, ⟨epoch, s.length, answer, branches.toList⟩)

end RawGoal

private def report (data : ByteArray) : IO Unit := do
  match RawGoal.read data with
  | .error _ => IO.println "null"
  | .ok (canonical, target) =>
    IO.println (Lean.Json.mkObj [("canonical", .str canonical), ("target", Lean.toJson target)]).compress

/-- The test harness supplies raw bytes. Each decoder independently enumerates
    substitutions of the short test case in position and byte order. -/
def main (args : List String) : IO Unit := do
  let edits := args.head? == some "--substitute"
  for file in (if edits then args.drop 1 else args) do
    let bytes ← IO.FS.withFile file .read fun stream => do
      let mut data := ByteArray.empty
      while data.size ≤ 65536 do
        let chunk ← stream.read (65537 - data.size).toUSize
        if chunk.isEmpty then break
        data := data ++ chunk
      return data
    if edits then
      if bytes.size > 256 then throw (IO.userError "expected a short substitution case")
      for i in [:bytes.size] do
        for b in [:256] do
          if bytes[i]!.toNat != b then report (bytes.set! i b.toUInt8)
    else report bytes
