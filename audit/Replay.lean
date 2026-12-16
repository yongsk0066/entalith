import audit.Assemble
import audit.Kernel

namespace Entalith.Audit
open Lean

def issueReport (issue : Issue) (extra : List (String × Json) := []) : Json :=
  let code := match issue.kind with
    | .invalid => 3
    | .pending => 2
    | .denied => 1
  Json.mkObj ([("code", toJson code), ("line", toJson issue.line), ("reason", toJson issue.detail)] ++ extra)

def names (deps : Closure) : Json :=
  toJson ((deps.keysArray.qsort Name.lt).map Name.toString)

private def collect (env : Environment) (roots : Array Name) : Result Closure :=
  (dependencies env roots).mapError fun
    | .missing n => ⟨.invalid, 0, s!"missing dependency {n}"⟩
    | .unsupported n => ⟨.denied, 0, s!"unsupported dependency {n}"⟩

-- A generic theorem need not mention its actual arguments. Include every
-- intermediate type and term, including data with embedded proof fields.
private def proofRoots (assembly : Assembly) (goal : Judgment) : Array Name := Id.run do
  let mut roots := (assembly.steps.map (·.app.name)) ++ goal.type.getUsedConstants
  for step in assembly.steps do
    roots := roots ++ step.app.conclusion.type.getUsedConstants ++ step.term.getUsedConstants
    for condition in step.app.conditions do
      roots := roots ++ condition.test.getUsedConstants
  return roots

/-- File identity depends only on the statement. Check it in its own kernel
    before the candidate can submit a rule or leave a premise open. -/
def statementFor (env : Environment) (goal : Judgment) (image : Option String)
    (artifact : Option (List Nat)) : IO (Result Closure) := do
  let checked := collect env goal.type.getUsedConstants
  let .ok statement := checked | return checked
  if let some bytes := artifact then
    let some name := image |
      return .error ⟨.invalid, 0, "challenge has no image"⟩
    let forbidden := forbiddenAxioms statement
    unless forbidden.isEmpty do
      return .error ⟨.denied, 0, s!"unapproved statement axioms: {forbidden}"⟩
    let kernel ← replayClosure statement
    unless statement.contains name.toName && matchesImage kernel name.toName bytes do
      return .error ⟨.denied, 0, s!"artifact differs from reviewed {name}"⟩
  return .ok statement

def withImage (report : Json) (name : Option String) (bytes : Option (List Nat)) : Json :=
  if let (some image, some _) := (name, bytes) then
    report.setObjVal! "matched_image" (toJson image)
  else report

private def requireProp (kernel : Kernel.Environment) (goal : Judgment) : IO Unit := do
  let .ok (.sort .zero) := Kernel.check (Environment.ofKernelEnv kernel) {} goal.type |
    throw (IO.userError s!"ill-formed proposition {goal.label}")

/- A pool lives inside one proof graph, with one immutable source environment.
   Inspect all dependencies on the original expanded terms before sharing.
   The generated names and bodies never come from a file or another graph. -/
private structure Pool where
  kernel : Kernel.Environment
  loaded : NameSet := {}
  proofs : Std.HashMap Expr Name := {}
  uses : Nat := 0
  intern : Bool := false

private def Pool.load (pool : Pool) (deps : Closure) : IO Pool := do
  let delta := deps.filter fun n _ => !pool.loaded.contains n
  if delta.isEmpty then return pool
  let kernel ← extendClosure pool.kernel delta
  let loaded := delta.fold (fun seen n _ => seen.insert n) pool.loaded
  return {pool with kernel, loaded}

/-- Count actual replay, even if a later obligation prevents a commit.
    The counters are write-only during verification. -/
private structure Counts where
  requested : Nat := 0
  replayed : Nat := 0

private structure Store where
  accepted : IO.Ref Pool
  counts : IO.Ref Counts

private def Store.prepare (store : Store) (deps : Closure) : IO Pool := do
  let previous ← store.accepted.get
  let next ← previous.load deps
  store.counts.modify fun c =>
    ⟨c.requested + deps.size, c.replayed + (next.loaded.size - previous.loaded.size)⟩
  return next

private def Pool.reference (pool : Pool) (term : Expr) : Expr :=
  term.replace fun e => pool.proofs[e]?.map (fun n => mkConst n)

private def Pool.add (pool : Pool) (goal term : Expr) : IO Pool := do
  if let some n := pool.proofs[term]? then
    -- Recheck every use at its actual requested type.
    checkTerm pool.kernel goal (mkConst n)
    return {pool with uses := pool.uses + 1}
  let name := Name.num `Entalith.Checked.node pool.proofs.size
  let kernel ← prove pool.kernel name goal (pool.reference term)
  return {pool with kernel, proofs := pool.proofs.insert term name}

/-- A successful module can supply a proof step. A checked prefix, a type-only
    result and a serialized report cannot supply one. -/
structure CheckedStep where
  private mk ::
  private proof : Proof

def CheckedStep.name (step : CheckedStep) : Name := step.proof.app.name

/-- Import the original proof at the consumer's exact judgment. The consumer
    still discovers the full dependency closure and rechecks the term. -/
def CheckedStep.useAt? (step : CheckedStep) (required : Judgment) : Option Application := do
  let p := step.proof
  guard (p.app.conclusion.type == required.type)
  return {name := p.app.name, conclusion := required, premises := [],
          cost := p.size, build := fun _ => p.term}

structure CheckedModule where
  private mk ::
  private steps : Array Proof

/-- Use decidable equality on names so the publication theorem replays
    without relying on the general string comparison implementation. -/
def CheckedModule.find? (checked : CheckedModule) (label : String) : Option CheckedStep :=
  (checked.steps.find? (fun p => decide (p.step.label = label))).map CheckedStep.mk

structure ReplayResult where
  report : Json
  accepted : Option CheckedModule := none

private def verify (env : Environment) (goal : Judgment) (statement : Closure)
    (assembly : Assembly) (typesOnly : Bool) (store : Option Store) : IO ReplayResult := do
  let roots := proofRoots assembly goal
  match collect env roots with
  | .error issue => return {report := issueReport issue}
  | .ok deps =>
    let axioms := axiomNames deps
    let forbidden := forbiddenAxioms deps
    let imports := assembly.steps.filterMap fun step =>
      step.app.binding.map fun binding =>
        Json.mkObj [("rule", toJson step.app.name.toString), ("binding", toJson binding)]
    let details := [
      ("imports", Json.arr imports),
      ("statement", names statement), ("dependencies", names deps),
      ("axioms", toJson (axioms.map Name.toString)),
      ("used", toJson (assembly.steps.map (·.app.name.toString)))]
    if let some first := forbidden[0]? then
      let path := (explainAxiom deps roots first).map Name.toString
      return {report := Json.mkObj (("code", toJson 1) :: ("path", toJson path) ::
        ("reason", toJson s!"unapproved axioms: {forbidden}") :: details)}
    let mut pool ← match store with
      | some state => state.prepare deps
      | none => pure ({ kernel := ← replayClosure deps } : Pool)
    requireProp pool.kernel goal
    let key := if typesOnly then "typed" else "checked"
    let mut done : Array String := #[]
    for step in assembly.steps do
      requireProp pool.kernel step.app.conclusion
      if !typesOnly then
        for condition in step.app.conditions do
          let .ok valid := Kernel.isDefEq (Environment.ofKernelEnv pool.kernel) {} condition.test (mkConst `Bool.true) |
            throw (IO.userError "failed to check a Boolean obligation")
          unless valid do
            let issue : Issue := ⟨condition.failure, condition.line, condition.detail⟩
            return {report := issueReport issue ((key, toJson done) :: details)}
        if pool.intern then
          pool ← pool.add step.app.conclusion.type step.term
        else
          checkTerm pool.kernel step.app.conclusion.type step.term
      done := done.push step.app.conclusion.label
    let checked := (key, toJson done) :: details
    match assembly.root with
    | .error issue => return {report := issueReport issue checked}
    | .ok term =>
      let report := Json.mkObj (("code", toJson 0) :: checked)
      if typesOnly then return {report}
      checkTerm pool.kernel goal.type (if pool.intern then pool.reference term else term)
      if let some state := store then state.accepted.set pool
      return {report, accepted := some ⟨assembly.steps⟩}

/-- The default path has no prior state. -/
def replay (env : Environment) (goal : Judgment) (statement : Closure)
    (assembly : Assembly) (typesOnly : Bool := false) : IO Json :=
  return (← verify env goal statement assembly typesOnly none).report

structure GraphVerifier where
  check : Judgment → Assembly → IO ReplayResult
  work : IO Json

/-- Issue a new verifier for one ordered graph. The closure captures the
    environment. Only a successfully checked module extends its pool.
    Inline mode supplies a separate kernel for each module. -/
def graphVerifier (env : Environment) (share : Bool) (intern : Bool := true) : IO GraphVerifier := do
  let store ← if share then do
      let empty ← mkEmptyEnvironment
      let accepted ← IO.mkRef ({ kernel := empty.toKernelEnv, intern } : Pool)
      pure (some (⟨accepted, ← IO.mkRef {}⟩ : Store))
    else pure none
  let check : Judgment → Assembly → IO ReplayResult := fun goal assembly => do
    match ← statementFor env goal none none with
    | .error e => return {report := issueReport e}
    | .ok statement => verify env goal statement assembly false store
  let work : IO Json := do
    let some state := store | return .null
    let pool ← state.accepted.get
    let counts ← state.counts.get
    return Json.mkObj [("declarations", toJson pool.loaded.size),
      ("requested", toJson counts.requested), ("replayed", toJson counts.replayed),
      ("proofs", toJson pool.proofs.size), ("references", toJson pool.uses)]
  return ⟨check, work⟩

end Entalith.Audit
