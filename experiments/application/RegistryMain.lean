import experiments.application.Measured

/- The first octet is the constructor value. The seven token octets
   follow in order. Ignore the value and bit 3 of the third token byte. -/
open Lean

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected one question file")
  let data : Measured.Study ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  let (k, report, proofs) ← Measured.prepare data #[] #[]
  let layout : Measured.Layout :=
    ⟨8, 5, 3, 0xfffffffff7ffff00, 64, mkRawNatLit 0x42, mkRawNatLit 0x0a⟩
  Measured.check k report layout data proofs
