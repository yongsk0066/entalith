import library.wasm.Module
import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson

open Lean Entalith Wasm

structure Family where
  name : String
  bytes : List Nat
  mutate : Bool
  deriving FromJson

private def observe (m : Memory) : List Nat :=
  [0,1,65535,65536,1048576,1049088,1049344,1049345,m.size-1].map fun i =>
    if i < m.size then (m.data i).val else 256

-- Out-of-band sentinels distinguish a trap from any unsigned i32, and
-- an inaccessible address from any byte. Always continue with actual memory.
private def probe (name : List Nat) (src : Nat) : IO Unit := do
  let some mod := decodeModule name src | IO.println "outside"
  let some initial := instantiate mod | IO.println "uninstantiable"
  let mut m := initial
  let mut rows := #[toJson m.size, toJson (observe m)]
  for (x,y) in ([(0,12), (128,2), (1,1), (0xffffffff,0xfffffffe), (65535,259)] :
      List (Word × Word)) do
    let c := mod.code
    match invoke c m (c.setup.length + c.body.length + c.finish.length) x y with
    | .trap next =>
      rows := rows.push (toJson (4294967296 : Nat))
      m := next
    | .returned v next =>
      rows := rows.push (toJson v.val)
      m := next
    | _ => throw (IO.userError "unexpected malformed or exhausted execution")
    rows := rows.push (toJson (observe m))
  IO.println (Json.arr rows).compress

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected families")
  let families : List Family ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  for f in families do
    let name := f.name.toList.map Char.toNat
    let src := Octets.pack f.bytes
    probe name src
    if f.mutate then
      for bit in [:8*f.bytes.length] do probe name (src ^^^ (1 <<< bit))
