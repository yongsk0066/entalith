import language.ObservationGoal
import language.AffineReport
import library.binary.Decision

/- The verifier chooses the judgment from the independent question before
   decoding the proof. No symbol or import comes from the submitted data. -/
namespace Entalith.Language.Change
open Lean Audit Observation

def library := `library.binary.Decision

def profile : Json := Json.mkObj [
  ("library", toJson library.toString), ("goal", toJson (``Observation.Decision).toString)]

structure Selection where
  kind : String
  current : Expectation
  previous : Option Expectation
  deriving ToJson

def root (s : Selection) : Except String Judgment := do
  let g := s.current
  let output := Terms.output g.width g.answer
  let (name, label) ← match s.kind, s.previous with
    | "different", none => pure (``Question.different, s!"A permitted reading differs from {output}")
    | "conflict", none => pure (``Question.conflict, "Two permitted readings differ")
    | "empty", none => pure (``Question.empty, "No permitted input")
    | "preserve", some old => do
      unless old.answer == g.answer && old.width == g.width do throw "the public answers or widths differ"
      unless old.branches.length == 1 && g.branches.length == 1 do throw "transport requires one branch per model"
      pure (``Question.preserve, s!"Preserved unique reading {output}")
    | _, _ => throw "unsupported question or previous goal selection"
  let ty := mkApp5 (mkConst ``Observation.Decision) (mkConst name) (mkRawNatLit g.epoch)
    (mkRawNatLit g.width) (mkRawNatLit g.answer) (Terms.list ``Branch (g.branches.map Terms.branch))
  return ⟨s!"{label} at {g.epoch}", ty⟩

private def field (obj : Json) (key : String) : Except String String := do
  (← obj.getObjVal? key).getStr?

private def data (obj : Json) (key : String) : Except String (List Json) := do
  return (← (← obj.getObjVal? key).getArr?).toList

private def point (g : Expectation) (obj : Json) : Except String Expr := do
  unless (← obj.getObj?).size == 3 do throw "expected branch, input and reading"
  let id ← GoalJSON.natural obj "branch"
  let some b := g.branches.find? (·.source.branch == id) | throw "unknown branch"
  let x ← GoalJSON.mask (← field obj "input") b.source.inputs
  let value ← GoalJSON.mask (← field obj "reading") g.width
  return mkApp3 (mkConst ``Probe.Point.mk) (mkRawNatLit id) (mkRawNatLit x) (mkRawNatLit value)

private def negative (s : Selection) (goal : Judgment) (obj : Json) :
    Except String Application := do
  unless (← obj.getObj?).size == 4 && (← field obj "format") == "entalith.obstruction/1" do
    throw "expected observation obstruction evidence"
  let g := s.current
  let answer := mkRawNatLit g.answer
  let branches := Terms.list ``Branch (g.branches.map Terms.branch)
  let base := #[mkRawNatLit g.epoch, mkRawNatLit g.width]
  let rule := fun (name test : Name) (args tail : Array Expr) (reason : String) =>
    ({ name, conclusion := goal, premises := [], cost := args.size + tail.size + 2
       conditions := #[⟨1, reason, mkAppN (mkConst test) args, .denied⟩]
       build := fun _ => mkAppN (mkConst name) ((args.push Terms.reflTrue) ++ tail) } : Application)
  match s.kind with
  | "different" =>
    let [x] ← data obj "samples" | throw "expected one sample"
    return rule ``Decision.different ``Decision.differs (base ++ #[answer, branches, ← point g x])
      #[] "sample fails its equations, claimed reading or disagreement with the selected answer"
  | "conflict" =>
    let [x, y] ← data obj "samples" | throw "expected two samples"
    return rule ``Decision.conflict ``Decision.distinct (base ++ #[branches, ← point g x, ← point g y])
      #[answer] "samples must both be feasible and have the stated, different readings"
  | "empty" =>
    let proofs ← data obj "contradictions"
    unless proofs.length == g.branches.length do throw "expected one contradiction per branch"
    let ms ← (g.branches.zip proofs).mapM fun (b, row) => do
      unless (← row.getObj?).size == 2 && (← GoalJSON.natural row "branch") == b.source.branch do
        throw "contradictions must follow branch order"
      GoalJSON.mask (← field row "mix") b.source.equations.length
    return rule ``Decision.empty ``Decision.vacant (base ++ #[branches, Terms.masks ms])
      #[answer] "each branch must derive 0 = 1"
  | _ => throw "unsupported negative claim"

private def rows (obj : Json) (key : String) (count width : Nat) : Except String Expr := do
  let xs ← data obj key
  unless xs.length == count do throw s!"wrong number of {key} rows"
  return Terms.masks (← xs.mapM fun row => do GoalJSON.mask (← row.getStr?) width)

private def transport (old g : Expectation) (goal : Judgment) (obj : Json) :
    Except String (String × Application) := do
  unless (← obj.getObj?).size == 9 && (← field obj "format") == "entalith.transport/1" do
    throw "expected observation transport evidence"
  let [a] := old.branches | throw "expected one prior branch"
  let [b] := g.branches | throw "expected one current branch"
  let params := #[mkRawNatLit old.epoch, mkRawNatLit g.epoch, mkRawNatLit g.width]
  let args := #[Terms.branch a, Terms.branch b,
    ← rows obj "columns" a.source.inputs b.source.inputs,
    ← rows obj "equations" a.source.equations.length b.source.equations.length,
    mkRawNatLit (← GoalJSON.mask (← field obj "shift") a.source.inputs),
    mkRawNatLit (← GoalJSON.mask (← field obj "witness") b.source.inputs)]
  let test := mkAppN (mkConst ``Recode.check) (params ++ args)
  let term := mkAppN (mkConst ``Recode.apply) ((params.push (mkRawNatLit g.answer)) ++ args)
  let source ← field obj "previous_source"
  return (source, {
    name := ``Recode.apply
    conclusion := goal
    premises := [("prior", Terms.goal old)]
    cost := 12
    conditions := #[⟨1, "transport fails the current witness, affine map or public reading", test, .denied⟩]
    build := fun proofs => mkApp2 term proofs[0]! Terms.reflTrue
  })

private def liftData {α : Type} (e : Except String α) : Audit.Result α :=
  e.mapError fun message => ⟨.invalid, 1, message⟩

private def sourceResult {α : Type} (e : Checked α) : Audit.Result α :=
  e.mapError fun err => ⟨err.kind, err.span.line, "previous source, " ++ err.detail⟩

/-- Extend the very same checked plan with one final application. Rebuild
    every old step and all side conditions in the current environment. -/
def prepare (s : Selection) (goal : Judgment) (text : String) : Audit.Result Assembly := do
  let obj ← liftData (GoalJSON.syntaxCheck text.toUTF8 >>= Json.parse)
  unless (← liftData (field obj "kind")) == s.kind do
    throw ⟨.denied, 1, "evidence differs from the selected claim"⟩
  let (prior, app) ← match s.previous with
    | none => pure (#[], ← liftData (negative s goal obj))
    | some old => do
      let (source, use) ← liftData (transport old s.current goal obj)
      let doc ← sourceResult (parseDocument source)
      let p ← sourceResult (prepareAffine doc old)
      let _ ← p.assembly.root
      pure (p.assembly.steps, use)
  let refs := (prior.back?.map (·.step.label)).toList
  let id := "#decision"
  let step : Step := ⟨1, id, s.kind, refs⟩
  let plan ← finish ((prior.map (·.step)).push step) id 1
  let rule := fun (node : Step) => do
    if node.label == id then return app
    let some p := prior.find? (·.step.label == node.label) |
      throw (⟨.invalid, node.line, "missing previous proof step"⟩ : Issue)
    return p.app
  return assemble goal rule plan

def derivation (a : Assembly) : Json :=
  Json.arr (a.steps.map fun p => Json.mkObj [
    ("label", toJson p.step.label), ("rule", toJson p.step.rule),
    ("span", location ⟨p.step.line, 1, 1⟩),
    ("source", toJson (if p.step.label == "#decision" then "evidence" else "previous_source")),
    ("theorem", toJson p.app.name.toString), ("arguments", toJson p.step.args),
    ("result", toJson p.app.conclusion.label)])

end Entalith.Language.Change
