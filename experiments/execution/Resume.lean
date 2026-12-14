import language.Elaborate
import library.wasm.Resume

open Lean Entalith Entalith.Language Wasm.Trace

structure Edit where
  original : Request
  changed : Request
  keep : Nat
  deriving FromJson

private def interpret (req : Request) : Option Invocation.Model := do
  let doc ← (parseDocument req.plan).toOption
  guard (doc.profile == .wasm)
  (Invocation.read doc (← req.execution)).toOption

/-- Attempt to reuse even a stale prefix. The common checker is responsible
    for detecting a bad proposal. No saved verdict is supplied. -/
private def compare (row : Edit) : IO Json := do
  let some base := interpret row.original | throw (IO.userError "bad baseline")
  let prior := base.target.events.take row.keep
  let some point := save (Invocation.ascii base.target.build)
    (Invocation.ascii base.target.name) base.image prior |
    throw (IO.userError "could not save prefix")
  let some next := interpret row.changed |
    return Json.mkObj [("path", toJson "input"),("ok",toJson false),
      ("fresh",toJson 0),("incremental",toJson 0)]
  let build := Invocation.ascii next.target.build
  let name := Invocation.ascii next.target.name
  let events := next.target.events
  let rest := events.drop row.keep
  let reused := point.matchesInput build name next.image events rest
  let actual := recheck point build name next.image events rest
  let clean := check name next.image events
  unless actual == clean do throw (IO.userError "clean and incremental checks disagree")
  let fresh := match start name next.image with
    | none => 0
    | some (c, m) => attempts c m events
  let incremental := if reused then attempts point.code point.current rest else fresh
  return Json.mkObj [("path", toJson (if reused then "resume" else "clean")),("ok",toJson clean),
    ("fresh",toJson fresh),("incremental",toJson incremental)]

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected edits file")
  let rows : List Edit ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  for row in rows do IO.println (← compare row).compress
