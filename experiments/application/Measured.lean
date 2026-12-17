import experiments.application.Storage
import experiments.callers.Audit
import language.Change

/- Connect the ordinary submitted evidence to numeric observations using
   the same driver for every application. No program or proposal is run. -/
namespace Measured
open Lean Entalith.Audit Entalith.Language CallerAudit

structure Layout where
  inputs : Nat
  shift : Nat
  width : Nat
  mask : Nat
  bits : Nat
  first : Expr
  second : Expr

private def expect (ok : Bool) (what : String) : IO Unit :=
  unless ok do throw (IO.userError what)

private def computes (k : Kernel.Environment) (expected : Bool) (term : Expr) : IO Unit := do
  let value := mkConst (if expected then ``Bool.true else ``Bool.false)
  let goal := mkApp3 (mkConst ``Eq [.succ .zero]) (mkConst ``Bool) term value
  checkTerm k goal (mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) value)

structure Reading where
  raw : String
  plan : String
  deriving FromJson

structure Dispute where
  raw : String
  left : Nat
  right : Nat
  deriving FromJson

structure Records where
  columns : List Nat
  retained : Nat
  control : Nat
  deriving FromJson

structure Study where
  tables : List Records
  readings : List Reading
  disputes : List Dispute
  transfer : Option String
  deriving FromJson

private def recheck (verifier : GraphVerifier) (reading : Reading) :
    IO (Expectation × Expr) := do
  let (_, expected) ← IO.ofExcept (RawGoal.read reading.raw.toUTF8)
  expect (expected.branches.length == 1) "one branch required"
  let .ok doc := parseDocument reading.plan | throw (IO.userError "invalid source")
  let .ok prepared := prepareAffine doc expected | throw (IO.userError "mismatched contract")
  let result ← verifier.check (Terms.goal expected) prepared.assembly
  expect result.accepted.isSome "unverified contract"
  let .ok term := prepared.assembly.root | throw (IO.userError "missing root")
  return (expected, term)

private def field (layout : Layout) (columns : List Expr) : Expr :=
  let values := #[layout.inputs, layout.shift, layout.width, layout.mask]
  mkAppN (mkConst ``Application.Storage.Field.mk) ((values.map mkRawNatLit).push (Terms.list ``Nat columns))

private structure Transfer where
  kernel : Kernel.Environment
  args : Array Expr
  field : Expr
  retained : Expr

private def stored (k : Kernel.Environment) (layout : Layout) (table : Records)
    (q : Expectation) : IO Transfer := do
  let [b] := q.branches | throw (IO.userError "one branch required")
  expect (b.source.inputs == layout.inputs && q.width == layout.width) "unexpected dimensions"
  let limit := 2^(2^layout.inputs)
  expect (table.columns.length == layout.bits && table.columns.all (· < limit) &&
    table.retained < 2^layout.bits && table.control < 2^layout.bits) "incomplete numeric table"
  let branch := (Terms.goal q).type.appArg!.appFn!.appArg!
  let xs := field layout (table.columns.map mkRawNatLit)
  let retained := mkRawNatLit table.retained
  let args := #[xs, retained, mkRawNatLit table.control,
    layout.first, layout.second, mkRawNatLit q.epoch, branch]
  let target := mkAppN (mkConst ``Application.Storage.Linked) args
  let proof := mkAppN (mkConst ``Application.Storage.connect) (args.push Terms.reflTrue)
  let kernel ← prove k `Entalith.Checked.transfer target proof
  -- Change one bit of one actual return. Only a retained bit should invalidate the filter.
  let flip := fun j => do
    let bit := mkApp2 (mkConst ``Nat.shiftLeft) (mkRawNatLit 1) layout.first
    let cols := (table.columns.map mkRawNatLit).modify j fun c => mkApp2 (mkConst ``Nat.xor) c bit
    let changed := field layout cols
    computes k (!layout.mask.testBit j) (mkAppN (mkConst ``Application.Storage.check)
      #[changed, retained, mkRawNatLit q.epoch, branch])
  let bits := List.range layout.bits
  let some visible := bits.find? layout.mask.testBit | throw (IO.userError "empty mask")
  flip visible
  if let some hidden := bits.find? (fun j => !layout.mask.testBit j) then flip hidden
  return ⟨kernel, args.push (mkConst `Entalith.Checked.transfer), xs, retained⟩

/-- Optionally apply an additional checked consequence to each actual
    table result. The selected driver supplies its own fixed theorems. -/
structure Consequence where
  recovery : Kernel.Environment → Array Expr → Expr → IO Unit := fun _ _ _ => pure ()
  disagreement : Kernel.Environment → Array Expr → Expr → IO Unit := fun _ _ _ => pure ()

private def recover (k : Kernel.Environment) (layout : Layout) (table : Records)
    (q : Expectation) (result : Expr) (next : Consequence) : IO Unit := do
  checkTerm k (Terms.goal q).type result
  let use ← stored k layout table q
  let claim := fun n => mkApp3 (mkConst ``Application.Storage.Result)
    use.field use.retained (mkRawNatLit n)
  let application := mkAppN (mkConst ``Application.Storage.recover)
    (use.args ++ #[mkRawNatLit q.answer, result])
  checkTerm use.kernel (claim q.answer) application
  reject use.kernel (claim (q.answer ^^^ 1)) application
  next.recovery use.kernel #[use.field, use.retained, mkRawNatLit q.answer] application

private def refute (k : Kernel.Environment) (layout : Layout) (table : Records)
    (pair : Dispute) (next : Consequence) : IO Unit := do
  let (_, q) ← IO.ofExcept (RawGoal.read pair.raw.toUTF8)
  let [b] := q.branches | throw (IO.userError "one branch required for the pair")
  expect (pair.left < 2^b.source.inputs && pair.right < 2^b.source.inputs) "assignment too large"
  let goal := (Terms.goal q).type
  let params := #[mkRawNatLit q.epoch, mkRawNatLit q.width, goal.appArg!, mkRawNatLit pair.left]
  let proof := mkAppN (mkConst ``Application.conflict)
    (params ++ #[mkRawNatLit pair.right, Terms.reflTrue, mkRawNatLit q.answer])
  checkTerm k (mkApp (mkConst ``Not) goal) proof
  let use ← stored k layout table q
  let left := mkRawNatLit pair.left
  let right := mkRawNatLit pair.right
  let conflict := mkApp4 (mkConst ``Application.Storage.Disagreement) use.field use.retained left right
  let application := mkAppN (mkConst ``Application.Storage.conflict)
    (use.args ++ #[left, right, Terms.reflTrue, Terms.reflTrue])
  checkTerm use.kernel conflict application
  next.disagreement use.kernel #[use.field, use.retained, left, right] application
  computes k false (mkAppN (mkConst ``Application.disagrees) (params.push (mkRawNatLit pair.left)))

abbrev Proofs := List (Expectation × Expr)

def prepare (data : Study) (modules roots : Array Name) : IO (Kernel.Environment × Json × Proofs) := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := Change.library}] {}
  let verifier ← graphVerifier env false
  let proofs ← data.readings.mapM (recheck verifier)
  expect (proofs.length == 2 && data.disputes.length == 2) "missing study results"
  let proofs ← match data.transfer, proofs with
    | some text, [(prior, proof), (current, _)] => do
      let selection : Change.Selection := ⟨"preserve", current, some prior⟩
      let target ← IO.ofExcept (Change.root selection)
      let .ok prepared := Change.prepare selection target text |
        throw (IO.userError "malformed change evidence")
      let checked ← verifier.check target prepared
      expect checked.accepted.isSome "unverified change evidence"
      let .ok term := prepared.root | throw (IO.userError "missing transferred proof")
      expect (term.appFn!.appArg! == proof) "different prior proof"
      -- The transferred result replaces the repair in the very same
      -- chart and numeric table proofs below.
      pure [(prior, proof), (current, term)]
    | _, _ => pure proofs
  let required := proofs.foldl (fun names p => names ++ p.2.getUsedConstants)
    (roots ++ #[`Application.conflict, `Application.Storage.connect,
      `Application.Storage.recover, `Application.Storage.conflict])
  let loads := if data.transfer.isSome then modules.push Change.library else modules
  let (k, report) ← kernel (loads.push `experiments.application.Storage)
    (required.toList.eraseDups.toArray.qsort Name.lt)
  let report := if data.transfer.isSome then report.setObjVal! "transferred" (toJson 1) else report
  return (k, report, proofs)

def check (k : Kernel.Environment) (report : Json) (layout : Layout) (data : Study)
    (proofs : Proofs) (next : Consequence := {}) : IO Unit := do
  let [base, repair, loss] := data.tables | throw (IO.userError "expected three numeric tables")
  for (q, proof) in proofs, table in [base, repair] do recover k layout table q proof next
  for pair in data.disputes do refute k layout loss pair next
  let report := report.setObjVal! "tables" (toJson data.tables.length)
  IO.println ((report.setObjVal! "recovered" (toJson proofs.length)).setObjVal!
    "refuted" (toJson data.disputes.length)).compress

end Measured
