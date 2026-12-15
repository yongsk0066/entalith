import language.ObservationGoal
import language.Terms
import audit.Kernel

/- Bind each counterexample to the same goal bytes as its direct proof attempt. -/
open Lean Entalith.Language Entalith.Audit

private structure Pair where
  question : String
  original : String
  x : Nat
  y : Nat
  deriving FromJson

private def check (k : Kernel.Environment) (raw : String) (x y : Nat) (valid : Bool) : IO Unit := do
  let (_, selected) ← IO.ofExcept (RawGoal.read raw.toUTF8)
  let contract := (Terms.goal selected).type
  let #[epoch, width, answer, branches] := contract.getAppArgs |
    throw (IO.userError "expected an observation contract")
  let claim := mkApp (mkConst ``Not) contract
  let proof := mkAppN (mkConst `FieldConflict.refute)
    #[epoch, width, branches, mkRawNatLit x, mkRawNatLit y, Terms.reflTrue, answer]
  if valid then checkTerm k claim proof
  else
    let decl := Declaration.thmDecl {
      name := `Entalith.Checked.changed, levelParams := [], type := claim, value := proof
    }
    match k.addDeclCore 0 0 decl none with
    | .error (.appTypeMismatch ..) => pure ()
    | _ => throw (IO.userError "expected the comparison with true to fail")

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected counterexample input")
  let pairs : List Pair ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `experiments.checksum.Conflict}] {}
  let roots := #[`FieldConflict.refute, ``Eq.refl]
  let .ok deps := dependencies env roots | throw (IO.userError "missing counterexample theorem")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected assumptions")
  let k ← replayClosure deps
  for p in pairs do
    check k p.question p.x p.y true
    check k p.question p.x p.x false
    check k p.original p.x p.y false
  IO.println (Json.mkObj [("refuted", toJson pairs.length), ("refused", toJson (2 * pairs.length)),
    ("dependencies", toJson deps.size), ("axioms", toJson (axiomNames deps).toList)]).compress
