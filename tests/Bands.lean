import Lean.Data.Json
import library.sampling.Mean

/- One calibrated representative per ideal sum. Report both decisions
   for each observation, without receiving the expected table. -/
open Lean Entalith.Sampling

private def row (b : Band) (examples : Array Taps) : String := Id.run do
  let mut answer := ""
  for p in examples do
    let flags := (possible .symmetric b p).toNat + 2 * (possible .directed b p).toNat
    answer := answer.push (Char.ofNat (48 + flags))
  return answer

def main (args : List String) : IO Unit := do
  let file :: mode := args | throw (IO.userError "expected calibration file")
  let data : Array ((Nat × Nat) × (Nat × Nat)) ←
    IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  let mut examples := #[]
  for i in [:data.size] do
    let ((x,y),(u,v)) := data[i]!
    let p : Taps := ⟨x,y,u,v⟩
    unless valid p && u + v == i do throw (IO.userError "bad representative")
    examples := examples.push p
  match mode with
  | [] =>
    for k in [:256] do
      IO.println (row ⟨2*k, 2*k⟩ examples)
      IO.println (row ⟨2*k - 1, min 510 (2*k + 1)⟩ examples)
  | ["all"] =>
    for lo in [:511] do
      for hi in [lo:511] do
        IO.println (row ⟨lo,hi⟩ examples)
  | _ => throw (IO.userError "expected a file and optional all")
