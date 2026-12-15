import audit.Replay
import proofs.Spare

/- Independent fifth entry point for a controlled addition to the review.
   One available witness, two requested values. No changes to the board. -/
open Lean Entalith.Audit

private structure Input where
  number : Nat
  deriving FromJson, ToJson

private def library := `proofs.Spare
private def contract := ``Spare.Fits

private def fits (n : Nat) : Judgment :=
  ⟨s!"fits {n}", mkApp (mkConst contract) (mkNatLit n)⟩

private def check (env : Environment) (req : Input) : IO Json := do
  let goal := fits req.number
  let proof : Application := {
    name := ``Spare.nibble, premises := [], conclusion := fits 4,
    build := fun _ => mkConst ``Spare.nibble, cost := 1 }
  let plan : Plan := ⟨#[⟨1, "word", "nibble", []⟩], "word", 2⟩
  let .ok statement ← statementFor env goal none none |
    throw (IO.userError "missing independent statement")
  replay env goal statement (assemble goal (fun _ => .ok proof) plan)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a single request file")
  let requests : List Input ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := library }] {}
  let profile := Json.mkObj [("library", toJson library.toString), ("goal", toJson contract.toString)]
  for req in requests do
    let report ← check env req
    IO.println (Json.mkObj [("profile", profile), ("input", toJson req), ("report", report)]).compress
