import audit.Kernel

open Lean Entalith.Audit

private def seqTerm (xs : List Nat) : Expr :=
  xs.foldr (fun x rest => mkApp3 (mkConst ``List.cons [.zero]) (mkConst ``Nat)
    (mkRawNatLit x) rest) (mkApp (mkConst ``List.nil [.zero]) (mkConst ``Nat))

/-- Direct reconstruction, using the final hypothesis once per path.
    Within the three lambdas, #0 is the hypothesis and #1 is the postcondition. -/
private def direct (P state path : Expr) : List Nat → Expr
  | [] => mkApp2 (mkBVar 0) state path
  | i :: is =>
    let n := mkRawNatLit i
    let next := mkApp2 (mkConst `Branch.next) n P
    let branch := fun (b : Expr) => direct next (mkApp3 (mkConst `Branch.move) n b state)
      (mkApp5 (mkConst `Branch.take) n b P state path) is
    mkApp6 (mkConst `Branch.fork) n (seqTerm is) (mkBVar 1) state
      (branch (mkConst ``Bool.true)) (branch (mkConst ``Bool.false))

private def build (xs : List Nat) (share : Bool) : Expr :=
  let ops := seqTerm xs
  let s := mkBVar 2
  let body := if share then mkApp4 (mkConst `Branch.shared) ops s (mkBVar 1) (mkBVar 0)
    else direct (mkApp (mkConst `Branch.origin) s) s (mkApp (mkConst `Branch.first) s) xs
  let need := mkApp3 (mkConst `Branch.Need) ops (mkBVar 1) (mkBVar 0)
  mkLambda `s .default (mkConst `Branch.State)
    (mkLambda `q .default (mkConst `Branch.Post) (mkLambda `h .default need body))

private def nodes (set : Std.HashSet Expr) (e : Expr) : Std.HashSet Expr :=
  if set.contains e then set else
    let next := set.insert e
    match e with
    | .app f a | .lam _ f a _ => nodes (nodes next f) a
    | _ => next

-- Count the final hypothesis references in the body, excluding binder types.
private def uses : Expr → Nat
  | .bvar 0 => 1
  | .app f a => uses f + uses a
  | _ => 0

private def environment (env : Environment) (claim proof : Expr) : IO Closure := do
  let .ok deps := dependencies env (claim.getUsedConstants ++ proof.getUsedConstants) |
    throw (IO.userError "unsupported dependency")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected axiom")
  return deps

private def timeRoute (env : Environment) (xs : List Nat) (share : Bool) : IO Json := do
  let claim := mkApp (mkConst `Branch.Goal) (seqTerm xs)
  let proof := build xs share
  let deps ← environment env claim proof
  let before ← IO.monoNanosNow
  let kernel ← replayClosure deps
  let middle ← IO.monoNanosNow
  checkTerm kernel claim proof
  let after ← IO.monoNanosNow
  let references := uses proof.bindingBody!.bindingBody!.bindingBody!
  unless references == (if share then 1 else 2^xs.length) do
    throw (IO.userError "wrong number of premises")
  return Json.mkObj [
    ("n", toJson xs.length), ("route", toJson (if share then "join" else "direct")),
    ("uses", toJson references), ("tree", toJson proof.sizeWithoutSharing),
    ("distinct", toJson (nodes {} proof).size), ("bytes", toJson (toString proof).utf8ByteSize),
    ("dependencies", toJson deps.size), ("replay_ns", toJson (middle-before)),
    ("root_ns", toJson (after-middle))]

def main (args : List String) : IO Unit := do
  let [times] := args | throw (IO.userError "expected number of repetitions")
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `experiments.execution.Branch }] {}
  let .ok deps := dependencies env #[`Branch.faithful, `Branch.interval_loses, `Entalith.Join.cover] |
    throw (IO.userError "missing reference laws")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unsupported reference laws")
  discard <| replayClosure deps
  for i in [:(times.toNat?.getD 1)] do
    for n in [1,2,4,8,10] do
      for choice in [false,true] do
        let row ← timeRoute env (List.range' 1 n) (if i%2 == 0 then choice else !choice)
        IO.println row.compress
