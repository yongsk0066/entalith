import language.GoalJSON
import library.address.Model
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Address
open Lean

deriving instance ToJson for Point
deriving instance ToJson for Occurrence
deriving instance ToJson for Cut
deriving instance ToJson for Axis
deriving instance ToJson for Request
deriving instance ToJson for Query
deriving instance ToJson for Proof

structure Expectation where
  request : Request
  query : Query
  deriving ToJson

end Entalith.Address

namespace Entalith.Language.Addr
open Lean Address GoalJSON

/-- The same high bit as the direct caller theorem preserves leading zeros. -/
def digest (text : String) (width : Nat) : Result Nat := do
  unless text.length == width do throw s!"expected {width} hex digits"
  text.toList.foldlM (fun n d => do return 16*n + (← hexDigit d)) 1

private def small (j : Json) (limit : Nat) : Result Nat := do
  let n ← j.getNat?
  if n > limit then throw s!"expected 0..{limit}"
  return n

private def signed (j : Json) : Result Int := do
  let i ← j.getInt?
  unless i.natAbs ≤ 65535 do throw "coordinate or flow out of range"
  return i

private def entries (j : Json) (key : String) (lo hi : Nat) : Result (List Json) := do
  let xs ← (← j.getObjVal? key).getArr?
  unless lo ≤ xs.size && xs.size ≤ hi do throw key
  return xs.toList

private def point (j : Json) : Result Point := do
  let [x,y] := (← j.getArr?).toList | throw "point"
  return ⟨← signed x, ← signed y⟩

private def occurrence (j : Json) : Result Occurrence := do
  let [i,u,v,x,y,w,f,g] := (← j.getArr?).toList | throw "row"
  return ⟨← small i 26, ← small u 24, ← small v 24,
    ⟨← signed x, ← signed y⟩, ← small w 65535, ⟨← signed f, ← signed g⟩⟩

private def arc (j : Json) : Result Cut := do
  let [u,k,a,b,p] := (← j.getArr?).toList | throw "arc"
  return ⟨← small u 24, ← small k 53, ← small a 2, ← small b 2, ← small p 64⟩

private def bits (j : Json) (key : String) : Result Nat := do
  mask (← (← j.getObjVal? key).getStr?) 25

private def axis (j : Json) : Result Axis := do
  unless (← j.getObj?).size == 3 do throw "axis fields"
  return ⟨← (← entries j "groups" 25 25).mapM (small · 2),
    ← (← entries j "arcs" 0 54).mapM arc, ← bits j "mask"⟩

def read (raw : ByteArray) : Result (String × Address.Expectation) := do
  let j ← Json.parse (← syntaxCheck raw)
  unless (← j.getObj?).size == 14 && (← j.getObjVal? "format") == .str "entalith.address/1" do
    throw "expected entalith.address/1 and its thirteen fields"
  let revision ← digest (← (← j.getObjVal? "revision").getStr?) 40
  let build ← digest (← (← j.getObjVal? "build").getStr?) 64
  let r : Address.Request := ⟨revision, build, ← GoalJSON.natural j "run" 0 2,
    ← GoalJSON.natural j "anchor" 0 24, ← GoalJSON.natural j "excess" 0 63,
    ← (← entries j "positions" 25 25).mapM point, ← (← entries j "rows" 27 27).mapM occurrence,
    ← axis (← j.getObjVal? "x"), ← axis (← j.getObjVal? "y"), ← bits j "both",
    ← (← entries j "erasures" 0 100).mapM (small · 840)⟩
  let q : Address.Query := ⟨← GoalJSON.natural j "vertex" 0 24, ← (← j.getObjVal? "fixed").getBool?⟩
  return (j.compress, ⟨r, q⟩)

end Entalith.Language.Addr
