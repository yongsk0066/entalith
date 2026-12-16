import experiments.callers.Audit
import experiments.callers.SeamTrace

open Lean Entalith.Audit CallerAudit

private structure Input where
  pin : Nat
  build : Nat
  rows : List (List Int)
  seams : List (List (List Int))
  deriving FromJson

private def claim (input : Input) : Expr :=
  mkApp3 (mkConst `Pinned.Receipt) (mkRawNatLit input.pin) (mkRawNatLit input.build) (toExpr input.rows)

private def seamRuns (t : Input) : IO Json := do
  let (k, result) ← kernel #[`experiments.callers.SeamTrace]
    #[``Reduction.unique, ``Reduction.preserves, ``Reduction.liftCuts, ``Seam.unchanged,
      ``Seam.alignment, ``Seam.threshold, ``Seam.exactMask, ``Seam.boundary, ``Seam.recorded]
  let kinds := [(Seam.Run.original, ``Seam.Run.original), (.reversed, ``Seam.Run.reversed),
                (.raised, ``Seam.Run.raised)]
  unless t.seams.length == kinds.length do throw (IO.userError "expected three chart calls")
  let mut tests := 0
  for ((mode, name), actual) in kinds.zip t.seams do
    let expected := Seam.capture mode
    unless actual == expected do
      let first := (actual.zip expected).zipIdx.find? fun ((a, b), _) => a != b
      throw (IO.userError s!"{name} differs at row {first.map Prod.snd}, lengths {actual.length} and {expected.length}")
    let goal := fun (rows : List (List Int)) => mkApp4 (mkConst ``Seam.Receipt)
      (mkConst name) (mkRawNatLit t.pin) (mkRawNatLit t.build) (toExpr rows)
    let width := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Nat) (mkRawNatLit 1)
    let term := mkApp3 (mkConst ``Seam.recorded) (mkConst name) (mkRawNatLit t.build) width
    let stored ← prove k `Entalith.Checked.seam (goal actual) term
    -- Bind every recorded number. Also test empty rows, missing or
    -- repeated rows and the identity of the invocation and executable.
    let proof := mkConst `Entalith.Checked.seam
    for (row, i) in actual.zipIdx do
      for (n, j) in row.zipIdx do
        reject stored (goal (actual.set i (row.set j (n + 1)))) proof
        tests := tests + 1
    for bad in [actual.dropLast, actual ++ [[]], actual.eraseIdx 29,
                actual.insertIdx 29 (actual[29]?.getD [])] do
      reject stored (goal bad) proof
      tests := tests + 1
    for (revision, image) in [(t.pin ^^^ 1, t.build), (t.pin, t.build ^^^ 1)] do
      reject stored (mkApp4 (mkConst ``Seam.Receipt) (mkConst name)
        (mkRawNatLit revision) (mkRawNatLit image) (toExpr actual)) proof
      tests := tests + 1
    let j := if mode = .original then 29 else 52
    let some x := actual[j]? | throw (IO.userError "missing parallel row")
    let some y := actual[j+1]? | throw (IO.userError "missing parallel row")
    unless x.drop 1 == y.drop 1 && x != y do throw (IO.userError "expected two equal rows with distinct tags")
    reject stored (goal ((actual.set j y).set (j+1) x)) proof
    tests := tests + 1
  return result.setObjVal! "changed" (toJson tests)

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
  let seams ← seamRuns t
  IO.println ((result.setObjVal! "changed" (toJson (tests + 3))).setObjVal! "seams" seams).compress
