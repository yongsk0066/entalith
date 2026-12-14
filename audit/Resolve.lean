import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson
import Lean.Environment
import Lean.Util.InstantiateLevelParams
import audit.Plan

namespace Entalith.Audit
open Lean

/-- Only the reviewer can select the closed declarations filling data parameters.
    Premises and result name independent definitions of the instantiated laws. -/
structure Binding where
  arguments : List String
  premises : List String
  result : String
  universes : List Nat
  deriving FromJson, ToJson

structure Challenge where
  target : String
  goal : String
  moduleName : String
  rules : List (String × String)
  bindings : List (String × Binding) := []
  image : Option String := none
  deriving FromJson, ToJson

structure Signature where
  name : Name
  term : Expr
  binding : Option Binding
  premises : List (Name × Name)
  conclusion : Name

private def namedProp (env : Environment) (type : Expr) : Option Name := do
  let .const name [] := type | none
  let some (.defnInfo info) := env.find? name | none
  guard (info.type == .sort .zero && info.levelParams.isEmpty)
  return name

/-- Named propositions retain nominal identity. For an application such as
    `spec x`, require the exact body of the nominated independent declaration.
    Unfolding an arbitrary alias could identify different observations. -/
private def lawMatches (env : Environment) (law : Expr) (expected : Name) : Bool := Id.run do
  if let some name := namedProp env law then return name == expected
  let some (.defnInfo info) := env.find? expected | return false
  return info.type == .sort .zero && info.levelParams.isEmpty && info.value == law

private def parameter (env : Environment) (dom : Expr) (arg : Name) : Bool := Id.run do
  let some info := env.find? arg | return false
  unless info.levelParams.isEmpty && (info matches .defnInfo _ | .inductInfo _) do return false
  -- The type of a proof argument lives in Prop. Such arguments must come
  -- through premises. Data in Type may have proof fields. Main tracks the
  -- entire argument declaration, including those fields and their proofs.
  let .ok kind := Kernel.check env {} dom | return false
  let .ok false := Kernel.isDefEq env {} kind (.sort .zero) | return false
  let .ok true := Kernel.isDefEq env {} dom info.type | return false
  return true

/-- Specialize a dependent prefix, then expose a first-order list of laws.
    No data argument may depend on an earlier proof. All residual arguments
    are mandatory, even if the theorem ignores their values. -/
def resolve (env : Environment) (review : Challenge) (step : Step) : Result Signature := do
  let some decl := review.rules.lookup step.rule |
    throw ⟨.denied, step.line, s!"unregistered rule {step.rule}"⟩
  let name := decl.toName
  let some (.thmInfo thm) := env.find? name |
    throw ⟨.denied, step.line, s!"{name} is not a theorem"⟩
  let binding := review.bindings.lookup step.rule
  let universes := (binding.map Binding.universes).getD []
  unless universes.length == thm.levelParams.length && universes.all (· == 0) do
    throw ⟨.invalid, step.line, s!"{name} needs a closed level-zero specialization"⟩
  let levels := universes.map fun _ => Level.zero
  let mut term := mkConst name levels
  let mut ty := thm.type.instantiateLevelParams thm.levelParams levels
  let mut laws := []
  if let some spec := binding then
    for arg in spec.arguments do
      let .forallE binder dom body _ := ty |
        throw ⟨.invalid, step.line, s!"{name} has no parameter for {arg}"⟩
      unless parameter env dom arg.toName do
        throw ⟨.denied, step.line, s!"{step.rule}.{binder} cannot bind {arg}"⟩
      let value := mkConst arg.toName
      term := mkApp term value
      ty := body.instantiate1 value
    laws := spec.premises
  let mut premises := []
  for _ in [:ty.getForallArity] do
    let .forallE binder dom body _ := ty | break
    if body.hasLooseBVars then
      throw ⟨.invalid, step.line, s!"unresolved dependent parameter {name}.{binder}"⟩
    if binding.isSome then
      let expected :: rest := laws |
        throw ⟨.invalid, step.line, s!"{name} missing declared law for {binder}"⟩
      unless lawMatches env dom expected.toName do
        throw ⟨.denied, step.line, s!"{step.rule}.{binder} does not match {expected}"⟩
      premises := (binder, expected.toName) :: premises
      laws := rest
    else
      let some expected := namedProp env dom |
        throw ⟨.invalid, step.line, s!"{name} needs a named premise for {binder}"⟩
      premises := (binder, expected) :: premises
    ty := body
  if !laws.isEmpty || ty.isForall then
    throw ⟨.invalid, step.line, s!"{name} has an invalid premise count"⟩
  if let some spec := binding then
    unless lawMatches env ty spec.result.toName do
      throw ⟨.denied, step.line, s!"{step.rule} conclusion does not match {spec.result}"⟩
    return ⟨name, term, binding, premises.reverse, spec.result.toName⟩
  let some result := namedProp env ty |
    throw ⟨.invalid, step.line, s!"{name} needs a named conclusion"⟩
  return ⟨name, term, none, premises.reverse, result⟩

end Entalith.Audit
