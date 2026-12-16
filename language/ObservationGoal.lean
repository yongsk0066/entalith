import language.GoalJSON
import language.Affine

/- Independent observation-goal decoder. Its only input is a byte string.
   Share the target data types with the language, never its source parser. -/
namespace Entalith.Language.RawGoal
open Lean Entalith.Observation Entalith.Language GoalJSON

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
  let epoch ← GoalJSON.natural obj "epoch"
  let s ← (← obj.getObjVal? "answer").getStr?
  unless 1 ≤ s.length && s.length ≤ 16 do throw "answer"
  let answer ← mask s s.length
  let rows ← (← obj.getObjVal? "branches").getArr?
  unless 1 ≤ rows.size && rows.size ≤ 8 do throw "branches"
  let mut total := 5
  let mut branches : Array Branch := #[]
  for b in rows do
    unless (← b.getObj?).size == 8 do throw "branch fields"
    let id ← GoalJSON.natural b "id"
    if branches.any (·.source.branch == id) then throw "duplicate branch"
    let inputs ← GoalJSON.natural b "inputs" 1 32
    let eq ← matrix b "equations" "rhs" inputs
    let proj ← matrix b "project" "offset" inputs
    let view ← matrix b "observe" "bias" proj.rows.length
    unless view.rows.length == s.length do throw "output width"
    total := total + 5 + eq.rows.length + proj.rows.length + 2*view.rows.length
    if total > 256 then throw "records"
    branches := branches.push ⟨⟨epoch, id, inputs, eq.rows, eq.offset, proj⟩, view⟩
  return (obj.compress, ⟨epoch, s.length, answer, branches.toList⟩)

end Entalith.Language.RawGoal
