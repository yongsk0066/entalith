import language.Report

/- A lossless projection of named premise positions. Labels help a reader.
   Type agreement and eligible earlier proofs use the actual Lean expressions. -/
namespace Entalith.Language.Obligations
open Lean Audit

private def parameter (p : String × Judgment) : Json :=
  Json.mkObj [("slot", toJson p.1), ("type", toJson p.2.label)]

private def signature (alias form : String) (app : Application) : Json :=
  Json.mkObj [("rule", toJson alias), ("form", toJson form),
              ("theorem", toJson app.name.toString), ("result", toJson app.conclusion.label),
              ("premises", toJson (app.premises.map parameter))]

def registry (env : Environment) (c : Challenge) : Array Json :=
  c.rules.toArray.filterMap fun (alias, _) => do
    let app ← (registered env c ⟨0, "", alias, []⟩).toOption
    let form := if app.premises.isEmpty then "claim" else "compose"
    return signature alias form app

private def slot (line : Line) (earlier : Array Proof) (n : Nat)
    (required : String × Judgment) : Json := Id.run do
  let supplied := line.args[n]?
  let proof := supplied.bind fun arg => earlier.find? (·.step.label == arg)
  let actual := proof.map (·.app.conclusion)
  let candidates := earlier.filterMap fun p =>
    if p.app.conclusion.type == required.2.type then some p.step.label else none
  let state := if supplied.isNone then "missing"
    else if actual.any (·.type == required.2.type) then "matched" else "mismatch"
  let span := match line.origin with
    | .written => line.source.argumentSpan n
    | .family => line.source.pos 5
    | .generated => line.source.pos 1
  return Json.mkObj [("index", toJson n), ("slot", toJson required.1),
    ("required", toJson required.2.label), ("argument", toJson supplied),
    ("supplied", toJson (actual.map (·.label))), ("state", toJson state),
    ("candidates", toJson candidates), ("span", location span)]

private def node (line : Line) (earlier : Array Proof) (app : Application) (state : String) : Json :=
  let premises := app.premises.zipIdx.map fun (p, i) => slot line earlier i p
  let conditions := app.conditions.map fun c =>
    Json.mkObj [("line", toJson c.line), ("obligation", toJson c.detail)]
  Json.mkObj [("label", toJson line.label), ("rule", toJson line.rule),
    ("state", toJson state), ("span", location line.source.span),
    ("generated", toJson (line.origin == .generated)), ("arguments", toJson line.args),
    ("theorem", toJson app.name.toString), ("result", toJson app.conclusion.label),
    ("premises", toJson premises), ("conditions", Json.arr conditions)]

def nodes (lines : Array Line) (a : Assembly) : Array Json := Id.run do
  let mut prior := #[]
  let mut out := #[]
  for (line, proof) in lines.zip a.steps do
    out := out.push (node line prior proof.app "assembled")
    prior := prior.push proof
  if let some app := a.obstacle.bind (·.application) then
    if let some l := lines[prior.size]? then
      out := out.push (node l prior app "blocked")
  return out

def signatures (d : Derivation) : Array Json := Id.run do
  let mut out := #[]
  for (l, proof) in d.source.steps.zip d.assembly.steps do
    out := out.push (signature l.rule l.form proof.app)
  if let some app := d.assembly.obstacle.bind (·.application) then
    if let some l := d.source.steps[d.assembly.steps.size]? then
      out := out.push (signature l.rule l.form app)
  return out

def events (d : Derivation) : Array Json := Id.run do
  let .wasm model := d.interpretation | return #[]
  let users := d.source.steps.map (·.label)
  return (model.block.body.zipIdx.map fun (r, i) =>
    Json.mkObj [("index", toJson i), ("span", location r.span), ("applications", toJson users),
                ("event", toJson model.target.events[i]?), ("affected", toJson (affected d.source r.span.line))])

/-- Keep reasons on the strict path. A later diagnostic in a branch
    family is a separate advisory and cannot extend the assembled prefix. -/
def problem (env : Environment) (req : Request) (proof : Derivation) : Option Json := do
  let .error issue := proof.assembly.root | none
  let report := annotate env {req with typesOnly := false} proof (issueReport issue)
  let stop := proof.assembly.obstacle
  let keys := ["code", "reason", "span", "affected", "hint", "required", "advisories"]
  let data := keys.filterMap fun k => (report.getObjVal? k).toOption.map (k, ·)
  return Json.mkObj (data ++ [
    ("index", toJson (stop.bind (·.argument))),
    ("step", toJson (proof.source.steps[proof.assembly.steps.size]?.map (·.label)))])

end Entalith.Language.Obligations
