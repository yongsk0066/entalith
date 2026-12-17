import experiments.application.Measured
import experiments.application.Consumer

/- The first octet is the constructor value. The seven token octets
   follow in order. Ignore the value and bit 3 of the third token byte. -/
open Lean Entalith.Audit Application.Consumer

private def applyToFilter (conclusion rule : Name) (k : Kernel.Environment)
    (args : Array Expr) (proof : Expr) : IO Unit :=
  checkTerm k (mkAppN (mkConst conclusion) args) (mkAppN (mkConst rule) (args.push proof))

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected one question file")
  let data : Measured.Study ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  let (k, report, proofs) ← Measured.prepare data #[`experiments.application.Consumer]
    #[``maskBuilt, ``testBuilt, ``recover, ``refute]
  let layout : Measured.Layout :=
    ⟨8, 5, 3, 0xfffffffff7ffff00, 64, mkRawNatLit 0x42, mkRawNatLit 0x0a⟩
  for (subject, image, proof) in [(``retain, retainImage, ``maskBuilt), (``equal, equalImage, ``testBuilt)] do
    let goal := fun n => mkApp2 (mkConst ``Implements) (mkConst subject) (mkRawNatLit n)
    checkTerm k (goal image) (mkConst proof)
    CallerAudit.reject k (goal (image ^^^ 1)) (mkConst proof)
  Measured.check k (report.setObjVal! "components" (toJson 2)) layout data proofs
    ⟨applyToFilter ``Application.Consumer.Result ``recover, applyToFilter ``Conflict ``refute⟩
