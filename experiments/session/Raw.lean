import language.ObservationGoal

open Entalith.Language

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
