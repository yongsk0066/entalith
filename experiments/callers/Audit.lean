import audit.Kernel

namespace CallerAudit
open Lean Entalith.Audit

def kernel (modules roots : Array Name) : IO (Kernel.Environment × Json) := do
  let env ← importModules (modules.map (fun n => {module := n})) {}
  let .ok deps := dependencies env roots | throw (IO.userError "missing caller theorem")
  if let some n := (forbiddenAxioms deps)[0]? then
    throw (IO.userError s!"unexpected axiom {explainAxiom deps roots n}")
  let k ← replayClosure deps
  return (k, Json.mkObj [("dependencies", toJson deps.size),
    ("roots", toJson (roots.map Name.toString)), ("axioms", toJson (axiomNames deps).toList)])

def reject (k : Kernel.Environment) (goal term : Expr) : IO Unit := do
  let decl := Declaration.thmDecl {
    name := `Entalith.Checked.changed, levelParams := [], type := goal, value := term
  }
  match k.addDeclCore 0 0 decl none with
  | .error (.declTypeMismatch ..) => pure ()
  | _ => throw (IO.userError "expected changed trace to fail with a type mismatch")

end CallerAudit
