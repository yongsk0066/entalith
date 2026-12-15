import experiments.callers.Audit

open Lean Entalith.Audit CallerAudit

private structure Input where
  pin : Nat
  build : Nat
  rows : List (List Int)
  deriving FromJson

private def claim (input : Input) : Expr :=
  mkApp3 (mkConst `Pinned.Receipt) (mkRawNatLit input.pin) (mkRawNatLit input.build) (toExpr input.rows)

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected an address capture")
  let t : Input ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  initSearchPath (← findSysroot)
  let (k, result) ← kernel #[`experiments.callers.Pinned]
    #[`Directed.direction, `Directed.fixed, `Pinned.aligned, `Pinned.restore, `Pinned.minimal,
      `Pinned.cuts, `Pinned.recorded, `Pinned.notEverywhere]
  let width := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Nat) (mkRawNatLit 1)
  let term := mkApp2 (mkConst `Pinned.recorded) (mkRawNatLit t.build) width
  let stored ← prove k `Entalith.Checked.axis (claim t) term
  let proof := mkConst `Entalith.Checked.axis
  let mut tests := 0
  for (r, i) in t.rows.zipIdx do
    for (n, j) in r.zipIdx do
      reject stored (claim {t with rows := t.rows.set i (r.set j (n + 1))}) proof
      tests := tests + 1
  reject stored (claim {t with rows := t.rows.reverse}) proof
  reject stored (claim {t with pin := t.pin ^^^ 1}) proof
  reject stored (claim {t with build := t.build ^^^ 1}) proof
  IO.println (result.setObjVal! "changed" (toJson (tests + 3))).compress
