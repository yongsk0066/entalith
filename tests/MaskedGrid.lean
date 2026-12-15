import language.Sampling

/- Check both recognition and the separate evaluator against the engine.
   The expected results remain in the Python test process. -/

open Lean Entalith Entalith.Wasm Entalith.Sampling

structure Grid where
  points : List (Nat × Nat)
  rows : List (List Nat)
  deriving FromJson

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected grid")
  let tests : Grid ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  let name := "pair_mean".toList.map Char.toNat
  for row in tests.rows do
    let packed := Octets.pack row
    let some m := decodeModule name packed | throw (IO.userError "not a module")
    let some mem := instantiate m | throw (IO.userError "not initialized")
    let yes := Sampling.installed ⟨name,packed⟩
    let results ← tests.points.mapM fun (x,y) => do
      let .returned v _ := invoke m.code mem m.code.bound (input x) (input y) |
        throw (IO.userError "did not return")
      pure v.val
    IO.println (toJson (yes,results)).compress
