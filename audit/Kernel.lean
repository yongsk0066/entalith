import Lean.Compiler.Old
import Lean.Util.FoldConsts
import Lean.Replay
import encoding.Octets

namespace Entalith.Audit
open Lean

/- This layer sees only declarations and proof terms. It has no knowledge
   of the input grammar, rule aliases, or application examples. -/
inductive DependencyError where
  | missing (name : Name)
  | unsupported (name : Name)

abbrev Closure := Std.HashMap Name ConstantInfo

private def references (ci : ConstantInfo) : NameSet := Id.run do
  let mut names := ci.getUsedConstantsAsSet
  if let .inductInfo info := ci then
    for other in info.all do names := names.insert other
  return names

-- In Lean 4.36 a recursive partial definition has an opaque logical name.
-- Its compiled companion carries the partial flag. Inspect that flag without
-- executing the companion or attributing its body to the proof term.
private def hasPartialImplementation (env : Kernel.Environment) (ci : ConstantInfo) : Bool :=
  match ci with
  | .opaqueInfo _ => (env.find? (Compiler.mkUnsafeRecName ci.name)).any ConstantInfo.isPartial
  | _ => false

/-- Traverse types and bodies, including proofs hidden behind earlier theorems.
    Mutual inductives are a unit of kernel replay. -/
private partial def visit (env : Kernel.Environment) (n : Name) (seen : Closure) :
    Except DependencyError Closure := do
  if seen.contains n then return seen
  let some ci := env.find? n | throw (.missing n)
  if ci.isUnsafe || ci.isPartial || hasPartialImplementation env ci then
    throw (.unsupported n)
  let mut next := seen.insert n ci
  for dep in references ci do next ← visit env dep next
  return next

def dependencies (env : Environment) (roots : Array Name) : Except DependencyError Closure :=
  roots.foldlM (fun seen name => visit env.toKernelEnv name seen) {}

def axiomNames (deps : Closure) : Array Name :=
  (deps.toArray.filterMap fun (_, ci) =>
    if ci matches .axiomInfo _ then some ci.name else none).qsort Name.lt

def forbiddenAxioms (deps : Closure) : Array Name :=
  (axiomNames deps).filter (fun n => n != `propext && n != `Quot.sound)

/-- Explain the first policy failure with a shortest path from a submitted rule.
    Diagnosis uses the already computed closure and cannot authorize a proof. -/
def explainAxiom (deps : Closure) (roots : Array Name) (bad : Name) : List Name := Id.run do
  let mut paths := roots.map (fun n => [n])
  let mut seen : NameSet := .ofList roots.toList
  for i in [:deps.size + roots.size] do
    let some (n :: rest) := paths[i]? | break
    if n == bad then return (n :: rest).reverse
    let some ci := deps[n]? | continue
    for m in references ci do
      unless seen.contains m do
        seen := seen.insert m
        paths := paths.push (m :: n :: rest)
  return []

def prove (kernel : Kernel.Environment) (name : Name) (claim proof : Expr) :
    IO Kernel.Environment := do
  let decl := Declaration.thmDecl {
    name, levelParams := [], type := claim, value := proof
  }
  match kernel.addDeclCore 0 0 decl none with
  | .ok extended => return extended
  | .error err => throw (IO.userError (← (err.toMessageData {} |>.toString)))

def checkTerm (kernel : Kernel.Environment) (claim proof : Expr) : IO Unit :=
  discard <| prove kernel `Entalith.Checked.root claim proof

def checkAt (kernel : Kernel.Environment) (root : Name) (proof : Expr) : IO Unit :=
  checkTerm kernel (mkConst root) proof

/-- Bind an external byte stream by kernel conversion against the exact declaration
    reachable from the reviewed statement. A final marker binds trailing zeros.
    No code from the supplied file is imported or run. -/
def matchesImage (kernel : Kernel.Environment) (name : Name) (bytes : List Nat) : Bool := Id.run do
  if bytes.length > 16384 then return false
  let some packed := Octets.encode bytes | return false
  let value := mkNatLit packed
  let decl := Declaration.thmDecl {
    name := `Entalith.Checked.image, levelParams := [],
    type := mkApp3 (mkConst ``Eq [.succ .zero]) (mkConst ``Nat) (mkConst name) value,
    value := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Nat) value
  }
  return (kernel.addDeclCore 0 0 decl none).isOk

/-- Extend a kernel with declarations that have not yet been replayed in it. -/
def extendClosure (base : Kernel.Environment) (deps : Closure) : IO Kernel.Environment := do
  -- The primitive Quot declaration creates the other three constants together.
  let generated := [`Quot.mk, `Quot.lift, `Quot.ind]
  let inputs := generated.foldl (fun m n => m.erase n) deps
  let kernel ← base.replay inputs
  for n in generated do
    if let some ci := deps[n]? then
      unless kernel.find? n == some ci do
        throw (IO.userError s!"quotient mismatch at {n}")
  return kernel

/-- Replay only reachable declarations into an initially empty kernel. -/
def replayClosure (deps : Closure) : IO Kernel.Environment := do
  extendClosure (← mkEmptyEnvironment).toKernelEnv deps

end Entalith.Audit
