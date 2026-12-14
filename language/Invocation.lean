import language.Syntax
import library.wasm.Trace
import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Language.Invocation
open Lean Wasm Wasm.Trace

deriving instance FromJson, ToJson for Event

structure Target where
  name : String
  build : String
  events : List Event
  deriving FromJson, ToJson, BEq

/-- The independent goal selects the bytes by digest in the driver.
    Only that driver supplies the byte array. -/
structure Input where
  target : Target
  image : List Nat
  deriving FromJson

structure Model where
  target : Target
  block : Block
  image : Nat

def ascii (s : String) := s.toList.map Char.toNat

private def event (r : Row) : Checked Event := do
  let word := fun i s => natural (r.pos i) s 4294967295
  match r.words with
  | ["call", x, y, "returns", v, ";"] =>
    return .call (← word 1 x) (← word 2 y) (← word 4 v)
  | ["trap", x, y, ";"] => return .trap (← word 1 x) (← word 2 y)
  | ["write", a, "value", b, ";"] => return .write (← word 1 a) (← natural (r.pos 3) b 255)
  | ["byte", a, "equals", b, ";"] => return .byte (← word 1 a) (← natural (r.pos 3) b 255)
  | ["grow", n, ";"] => return .grow (← natural (r.pos 1) n 65536)
  | ["pages", n, ";"] => return .pages (← natural (r.pos 1) n 65536)
  | _ => invalid r.span "expected call, trap, write, byte, grow or pages"

def read (doc : Document) (input : Input) : Checked Model := do
  let r := doc.contract
  let ["contract", _, "=", "invoke", name, "abi", abi, "build", build, ";"] := r.words |
    invalid r.span "expected invoke export abi i32_i32_to_i32 build label;"
  checkName r 4 name
  checkName r 8 build
  if name != input.target.name then denied (r.pos 4) "export differs from the goal"
  if abi != "i32_i32_to_i32" then denied (r.pos 6) "expected ABI i32_i32_to_i32"
  if build != input.target.build then denied (r.pos 8) "build label differs from the goal"
  let [b] := doc.blocks.toList | invalid r.span "expected one trace block"
  let ["trace", id, "{"] := b.header.words | invalid b.header.span "expected trace name {"
  unless 1 ≤ b.body.size && b.body.size ≤ 16 do invalid b.header.span "expected 1..16 events"
  let events ← b.body.toList.mapM event
  if events.length != input.target.events.length then
    denied b.header.span "event count differs from the goal"
  for ((actual,want),row) in (events.zip input.target.events).zip b.body.toList do
    if actual != want then denied row.span "event differs from the goal"
  for l in doc.steps do
    unless l.form == "claim" && l.rule == "execute" && l.args == [id] do
      invalid (l.source.pos 3) s!"expected claim using execute({id})"
  return ⟨⟨name,build,events⟩,b,Octets.pack input.image⟩

def failure := "trace verification failed"

/-- Locate a failed check. This explanation runs only after rejection.
    The proof and its Boolean condition are checked in the kernel. -/
def diagnose (doc : Document) (model : Model) : Span × String := Id.run do
  let some mod := decodeModule (ascii model.target.name) model.image |
    return (doc.contract.pos 4, "image does not decode and type-check for this export")
  if mod.code.bound > 128 then return (doc.contract.pos 4, "trace profile exceeds 128 operations")
  let some initial := instantiate mod |
    return (doc.contract.pos 4, "active segment does not fit the initial memory")
  let mut mem := initial
  for (e,r) in model.target.events.zip model.block.body.toList do
    let some next := Trace.advance mod.code mem e |
      let issue := match e with
        | .call .. => "expected return disagrees with invocation"
        | .trap .. => "invocation did not trap"
        | .grow .. => "growth exceeds 65536 pages"
        | .pages .. => "page count disagrees with memory"
        | .byte .. => "byte is out of bounds or differs from memory"
        | .write .. => "write is out of bounds"
      return (r.span, issue)
    mem := next
  return (model.block.header.span, failure)

end Entalith.Language.Invocation
