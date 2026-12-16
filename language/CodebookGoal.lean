import language.GoalJSON
import library.codebook.Contract
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Codebook
open Lean

deriving instance ToJson, FromJson for Table
deriving instance ToJson for Query

structure Expectation where
  table : Table
  query : Query
  deriving ToJson

end Entalith.Codebook

namespace Entalith.Language.Book
open Lean Codebook GoalJSON

/-- A wire word is printed in transmission order with lowercase hex digits. -/
def word (s : String) (width : Nat) : Result Nat := do
  unless s.length == 2 * width do throw s!"expected {width} octets"
  let digits := s.toList.toArray
  let mut value := 0
  for i in [0:width] do
    let mut octet := 0
    for j in [0:2] do
      let some d := digits[2 * i + j]? | throw "missing hex digit"
      let base ← if d.isDigit then pure '0'.toNat else
        if 'a' ≤ d && d ≤ 'f' then pure ('a'.toNat - 10) else throw "expected lowercase hex"
      octet := 16 * octet + (d.toNat - base)
    value := value + octet * 256 ^ i
  return value

private def chunks (obj : Json) (key : String) (width : Nat) : Result (List Nat) := do
  let rows ← (← obj.getObjVal? key).getArr?
  unless rows.size == 16 do throw key
  rows.toList.mapM fun s => do word (← s.getStr?) (16 * width)

def read (raw : ByteArray) : Result (String × Expectation) := do
  let obj ← Json.parse (← syntaxCheck raw)
  unless (← obj.getObj?).size == 10 &&
      (← obj.getObjVal? "format") == .str "entalith.codebook/1" do throw "format"
  let epoch ← GoalJSON.natural obj "epoch"
  let width ← GoalJSON.natural obj "width" 1 7
  let table : Table := ⟨epoch, width, ← chunks obj "mapping" 1,
    ← chunks obj "codes" width, ← chunks obj "records" (width+1)⟩
  let mask ← word (← (← obj.getObjVal? "mask").getStr?) width
  let retained ← word (← (← obj.getObjVal? "retained").getStr?) width
  unless mask &&& retained == retained do throw "retained"
  let project ← GoalJSON.natural obj "project" 0 255
  let answer ← if (← obj.getObjVal? "answer") == .str "conflict" then pure none
    else pure (some (← GoalJSON.natural obj "answer" 0 255))
  return (obj.compress, ⟨table, mask, retained, project, answer⟩)

end Entalith.Language.Book
