import language.Invocation
import language.Terms

namespace Entalith.Language.Terms
open Lean Audit

section InvocationTerms
open Wasm.Trace

private def event : Event → Expr
  | .call x y v => mkApp3 (mkConst ``Event.call) (mkRawNatLit x) (mkRawNatLit y) (mkRawNatLit v)
  | .trap x y => mkApp2 (mkConst ``Event.trap) (mkRawNatLit x) (mkRawNatLit y)
  | .write a b => mkApp2 (mkConst ``Event.write) (mkRawNatLit a) (mkRawNatLit b)
  | .byte a b => mkApp2 (mkConst ``Event.byte) (mkRawNatLit a) (mkRawNatLit b)
  | .grow n => mkApp (mkConst ``Event.grow) (mkRawNatLit n)
  | .pages n => mkApp (mkConst ``Event.pages) (mkRawNatLit n)

private def invocationParams (g : Invocation.Target) (image : Nat) : Array Expr :=
  #[masks (ascii g.build), masks (ascii g.name),
    mkRawNatLit image, list ``Event (g.events.map event)]

def invocation (g : Invocation.Target) (image : Nat) : Judgment :=
  let label := s!"Invoke {g.name} across {g.events.length} events, build label {g.build}"
  ⟨label, mkAppN (mkConst ``Wasm.Trace.Contract) (invocationParams g image)⟩

def execute (m : Invocation.Model) (line : Nat) : Application :=
  let args := invocationParams m.target m.image
  let rule := ``Wasm.Trace.verified
  let test := mkAppN (mkConst ``Wasm.Trace.check) (args.extract 1 args.size)
  { name := rule
    premises := []
    conclusion := invocation m.target m.image
    cost := 6 + 4 * m.target.events.length
    conditions := #[⟨line, Invocation.failure, test, .denied⟩]
    build := fun _ => mkApp (mkAppN (mkConst rule) args) reflTrue }

end InvocationTerms
end Entalith.Language.Terms
