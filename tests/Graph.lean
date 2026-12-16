import audit.Modules

/- Exercise the cross-file proof boundary without a parser, profile, registry
   or observation model. All producer and consumer expressions are explicit. -/
open Lean Entalith.Audit

private def unitGoal : Judgment := named ``True

private def unitRule : Application :=
  {name := ``True.intro, premises := [], conclusion := unitGoal, cost := 1,
   build := fun _ => mkConst ``True.intro}

private def single (rule : Application) (goal : Judgment := unitGoal) : Assembly :=
  assemble goal (fun _ => .ok rule) ⟨#[⟨1, "fact", "start", []⟩], "fact", 2⟩

private def both : Judgment :=
  ⟨"both", mkApp2 (mkConst ``And) unitGoal.type unitGoal.type⟩

private def consumer (imported : Application) : Assembly :=
  let join : Application := {
    name := ``And.intro, premises := [("left", unitGoal), ("right", unitGoal)],
    conclusion := both, cost := 1,
    build := mkAppN (mkApp2 (mkConst ``And.intro) unitGoal.type unitGoal.type) }
  assemble both (fun step => if step.line == 1 then .ok imported else .ok join)
    ⟨#[⟨1, "copy", "import", []⟩, ⟨2, "pair", "join", ["copy", "copy"]⟩], "pair", 3⟩

private def refuse {α : Type} (result : Except String α) : IO Unit := do
  if result.isOk then throw (IO.userError "malformed publication succeeded")

private def checkGraph (env : Environment) (share intern : Bool) : IO Unit := do
  let v ← graphVerifier env share intern
  let expectFailure := fun (a : Assembly) => do
    let result ← v.check unitGoal a
    unless result.accepted.isNone && (result.report.getObjValAs? Nat "code").toOption == some 1 do
      throw (IO.userError "a failed module supplied evidence or received the wrong verdict")
  -- An actually checked step followed by a refusal must leave an empty pool.
  let incomplete := single unitRule (named ``False)
  unless incomplete.steps.size == 1 do throw (IO.userError "missing prefix")
  expectFailure incomplete
  if share then
    let stats ← v.work
    for key in ["declarations", "proofs", "references"] do
      unless (stats.getObjValAs? Nat key).toOption == some 0 do
        throw (IO.userError s!"refused prefix committed {key}")
  let some accepted := (← v.check unitGoal (single unitRule)).accepted |
    throw (IO.userError "valid producer refused")
  let names : ModuleTable Nat := .empty
  let offers := #[("fact", 7)]
  let (prior, empty) ← IO.ofExcept <| names.add "Refused" none offers
  let .error .label := prior.resolve "Refused" "fact" | throw (IO.userError "used a failed prefix")
  if !empty.isEmpty then throw (IO.userError "published a refused module")
  let .error .provider := prior.resolve "Source" "fact" | throw (IO.userError "forward reference")
  let (prior, _) ← IO.ofExcept <| prior.add "Private" (some accepted) #[]
  let .error .label := prior.resolve "Private" "fact" | throw (IO.userError "used a private step")
  refuse (prior.add "Private" (some accepted) offers)
  refuse (prior.add "Source" (some accepted) (offers ++ offers))
  refuse (prior.add "Source" (some accepted) #[("other", 7)])
  let (linked, _) ← IO.ofExcept <| prior.add "Source" (some accepted) offers
  let .ok fact := linked.resolve "Source" "fact" | throw (IO.userError "lost public step")
  if fact.data != 7 then throw (IO.userError "lost metadata")
  let step := fact.proof
  if (accepted.find? "other").isSome || (step.useAt? {unitGoal with type := mkConst ``False}).isSome then
    throw (IO.userError "resolved a wrong name or same-label, different-type judgment")
  let some imported := step.useAt? {unitGoal with label := "renamed"} |
    throw (IO.userError "presentation affected the requested judgment")
  -- A hit for the same term never skips policy or conversion conditions.
  expectFailure (single {imported with name := ``Classical.choice})
  let condition : Entalith.Audit.Condition := ⟨1, "false", mkConst ``Bool.false, .denied⟩
  expectFailure (single {imported with conditions := #[condition]})
  let some next := (← v.check both (consumer imported)).accepted |
    throw (IO.userError "the consumer could not extend the producer's closure")
  unless (next.find? "pair").isSome do throw (IO.userError "missing derived fact")
  if share && intern then
    unless ((← v.work).getObjValAs? Nat "references").toOption == some 1 do
      throw (IO.userError "unexpected number of imported proof references")
  IO.println s!"graph share={share} intern={intern} passed"

private def checkPublication : IO Unit := do
  let env ← importModules #[{module := `audit.Modules}] {}
  let .ok deps := dependencies env #[``ModuleTable.atomic] |
    throw (IO.userError "publication theorem is not closed")
  if let some n := (forbiddenAxioms deps)[0]? then
    throw (IO.userError s!"unexpected publication axiom {explainAxiom deps #[``ModuleTable.atomic] n}")
  let fresh ← replayClosure deps
  unless (fresh.find? ``ModuleTable.atomic).isSome do
    throw (IO.userError "publication theorem missing after replay")
  IO.println "atomic publication replayed under strict policy"

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `Init}] {}
  checkPublication
  checkGraph env false false
  checkGraph env true false
  checkGraph env true true
