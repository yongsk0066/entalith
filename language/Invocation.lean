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
  deriving FromJson, ToJson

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

/-- Unbound analysis can inspect a trace without receiving any image.
    The strict entry point below always supplies the independent target. -/
def describe (doc : Document) (expected : Option Target) : Checked (Target × Block) := do
  let r := doc.contract
  let ["contract", _, "=", "invoke", name, "abi", abi, "build", build, ";"] := r.words |
    invalid r.span "expected invoke export abi i32_i32_to_i32 build label;"
  checkName r 4 name
  checkName r 8 build
  if expected.any (·.name != name) then denied (r.pos 4) "export differs from the goal"
  if abi != "i32_i32_to_i32" then denied (r.pos 6) "expected ABI i32_i32_to_i32"
  if expected.any (·.build != build) then denied (r.pos 8) "build label differs from the goal"
  let [b] := doc.blocks.toList | invalid r.span "expected one trace block"
  let ["trace", id, "{"] := b.header.words | invalid b.header.span "expected trace name {"
  unless 1 ≤ b.body.size && b.body.size ≤ 16 do invalid b.header.span "expected 1..16 events"
  let events ← b.body.toList.mapM event
  if let some target := expected then
    if events.length != target.events.length then
      denied b.header.span "event count differs from the goal"
    for ((actual,want),row) in (events.zip target.events).zip b.body.toList do
      if actual != want then denied row.span "event differs from the goal"
  for l in doc.steps do
    unless l.form == "claim" && l.rule == "execute" && l.args == [id] do
      invalid (l.source.pos 3) s!"expected claim using execute({id})"
  return (⟨name,build,events⟩,b)

def read (doc : Document) (input : Input) : Checked Model := do
  let (target, block) ← describe doc (some input.target)
  return ⟨target, block, Octets.pack input.image⟩

def failure := "trace verification failed"

/-- Reuse the actual productions to locate a rejected section. This
    path supplies text only and never constructs or accepts a module. -/
private def imageIssue (name : String) (image : Nat) : String := Id.run do
  let some (_, cur) := Wasm.magic.read image |
    return "expected the Wasm magic and version 1"
  let some (_, cur) := Wasm.signature.read cur |
    return "expected one (i32, i32) -> i32 function in sections 1 and 3"
  let some (_, cur) := Wasm.allocation.read cur |
    return "expected section 5 with one unshared memory, optionally after a one-entry table"
  let some (_, cur) := (Wasm.exports (ascii name)).read cur |
    return s!"expected section 7 with only memory and {name} exported, in that order"
  let some (code, _) := Wasm.codeSection.read cur |
    let body : Octets.Grammar Nat := do
      Octets.Grammar.literal [10]
      let _ ← readU32
      Octets.Grammar.literal [1]
      readU32
    let some (_, atLocals) := body.read cur |
      return "expected one function body in code section 10"
    if (localVector.read atLocals).isNone then
      return "expected zero or one additional i32 local in code section 10"
    return "check instructions, local indices, block structure and sizes in code section 10"
  if !valid code then return "invalid stack height or branch in code section 10"
  return "expected end of file or one complete active data segment in section 11"

private def eventIssue (code : Code) (m : Memory) (e : Event) : String := Id.run do
  match action m e with
  | .invoke x y expected =>
    match invoke code m code.bound x y with
    | .returned actual _ =>
      match expected with
      | some v => return s!"expected return {v}, observed {actual.val}"
      | none => return s!"invocation did not trap, returned {actual.val}"
    | .trap _ =>
      let some v := expected | return failure
      return s!"expected return {v}, observed a trap"
    | _ => return failure
  | .host _ =>
    match e with
    | .grow n => return s!"growth exceeds 65536 pages, requested {n} more at {m.size / 65536}"
    | .pages n => return s!"expected page count {n}, observed {m.size / 65536}"
    | .byte a v =>
      if a < m.size then return s!"byte {a} differs from memory, expected {v}, observed {(m.data a).val}"
      return s!"byte is out of bounds, address {a} in {m.size} bytes"
    | .write a v =>
      if a < m.size then return s!"write value {v} exceeds 255"
      return s!"write is out of bounds, address {a} in {m.size} bytes"
    | _ => return failure

/-- Locate a failed check. This explanation runs only after rejection.
    The proof and its Boolean condition are checked in the kernel. -/
def diagnose (doc : Document) (model : Model) : Span × String := Id.run do
  let some mod := decodeModule (ascii model.target.name) model.image |
    let why := imageIssue model.target.name model.image
    return (doc.contract.pos 4, s!"image does not decode for this profile ({why})")
  if mod.code.bound > Trace.maxOps then
    return (doc.contract.pos 4, s!"trace profile exceeds {Trace.maxOps} operations")
  let some initial := instantiate mod |
    return (doc.contract.pos 4, "active segment does not fit the initial memory")
  let mut mem := initial
  for (e,r) in model.target.events.zip model.block.body.toList do
    let some next := Trace.advance mod.code mem e |
      return (r.span, eventIssue mod.code mem e)
    mem := next
  return (model.block.header.span, failure)

end Entalith.Language.Invocation
