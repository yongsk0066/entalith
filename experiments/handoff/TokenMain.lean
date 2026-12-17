import experiments.handoff.Token
import experiments.application.BookProof
import experiments.callers.Audit

open Lean Entalith Entalith.Language Entalith.Audit CallerAudit Application.BookProof

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected the three caller questions")
  let cases : Array Test ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  unless cases.size == 3 do throw (IO.userError "incomplete caller study")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `library.codebook.Contract}] {}
  let mut roots := #[``Application.Token.Linked, ``Application.Token.check]
  let mut proofs := #[]
  for input in cases, i in [:cases.size] do
    let (table, obs, params, term) ← derive env input
    let (width, shift, answer) := if i == 1 then (8, 0, 214) else (3, 5, 6)
    unless obs.epoch == 1217 && obs.width == width && obs.answer == answer &&
        table.query.answer == (if i == 0 then some 192 else none) do
      throw (IO.userError "different question")
    let inputs := params ++ #[mkRawNatLit width, mkRawNatLit shift]
    let proof := mkAppN (mkConst ``Application.Token.link) (inputs ++ #[term, Terms.reflTrue])
    roots := roots ++ proof.getUsedConstants
    proofs := proofs.push (inputs, proof)
  let (k, report) ← kernel #[`experiments.handoff.Token] (roots.toList.eraseDups.toArray.qsort Name.lt)
  for (params, proof) in proofs do
    let statement := fun inputs => mkAppN (mkConst ``Application.Token.Linked) inputs
    checkTerm k (statement params) proof
    let wrong := params.set! 4 (mkRawNatLit 1)
    reject k (statement wrong) proof
    let test := mkAppN (mkConst ``Application.Token.check) wrong
    let .ok true := Kernel.isDefEq (Environment.ofKernelEnv k) {} test (mkConst `Bool.false) |
      throw (IO.userError "wrong reading offset admitted")
  IO.println ((report.setObjVal! "linked" (toJson proofs.size)).compress)
