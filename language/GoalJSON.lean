import Lean.Data.Json

namespace Entalith.Language.GoalJSON
open Lean

abbrev Result := Except String

/-- Check the lexical constraints before JSON numbers lose their notation.
    Lean's pinned JSON parser checks duplicate keys after unescaping. -/
def syntaxCheck (data : ByteArray) : Result String := do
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
      -- Only a digit can introduce an exponent. Boolean literals end in e.
      if c == '.' || (digits > 0 && (c == 'e' || c == 'E')) then throw "integer notation"
      digits := if c.isDigit then digits + 1 else 0
      if digits > 10 then throw "integer notation"
  return text

def natural (obj : Json) (key : String) (lo := 0) (hi := 4294967295) : Result Nat := do
  let n ← (← obj.getObjVal? key).getNat?
  unless lo ≤ n && n ≤ hi do throw key
  return n

def mask (s : String) (width : Nat) : Result Nat := do
  unless s.length == width do throw "mask length"
  let mut n := 0
  for c in s.toList.reverse do
    unless c == '1' || c == '0' do throw "bit"
    n := 2*n + (if c == '1' then 1 else 0)
  return n

def hexDigit (d : Char) : Result Nat := do
  if d.isDigit then return d.toNat - '0'.toNat
  if 'a' ≤ d && d ≤ 'f' then return d.toNat - 'a'.toNat + 10
  throw "expected lowercase hex"

end Entalith.Language.GoalJSON
