import experiments.application.Connection
import experiments.application.Measured
import experiments.callers.ChartInput

/- The chart and the caller of the proof use the same evidence in one fresh kernel. -/
open Lean Entalith.Audit Entalith.Language CallerAudit ChartInput

private structure Input where
  hits : List (List (List Nat))
  study : Measured.Study
  deriving FromJson

private def connect (k : Kernel.Environment) (s : Chart.Input) (h other : Chart.Hit)
    (q : Expectation) (result : Expr) : IO Unit := do
  let goal := (Terms.goal q).type
  let branches := goal.appArg!
  let epoch := mkRawNatLit q.epoch
  let target := fun n => mkApp5 (mkConst ``Application.Recovery)
    (inputExpr s) (hitExpr h) epoch (mkRawNatLit n) branches
  let proof := mkAppN (mkConst ``Application.recover)
    #[inputExpr s, hitExpr h, epoch, mkRawNatLit q.answer, branches,
      mkConst `Entalith.Checked.hit, result, refl true]
  checkTerm k (target q.answer) proof
  reject k (target (q.answer ^^^ 1)) proof
  computes k false (mkApp3 (mkConst ``Application.fitsChart) (hitExpr other) epoch branches)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected one question file")
  let data : Input ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  let [first, second] := data.hits | throw (IO.userError "expected two captures")
  let (s, h, w) ← chart first
  let (t, other, alt) ← chart second
  let (k, report, proofs) ← Measured.prepare data.study #[`experiments.application.Connection]
    #[`Chart.certified, `Application.recover]
  let stored ← prove k `Entalith.Checked.hit (joined s h) (certified s h w)
  checkTerm k (joined t other) (certified t other alt)
  for (q, proof) in proofs do connect stored s h other q proof
  let index := fun words => mkApp (mkConst ``Application.columns) (mkRawNatLit words)
  let layout : Measured.Layout := ⟨12, 0, 4, 0xffff, 16, index h.words, index other.words⟩
  Measured.check stored report layout data.study proofs
