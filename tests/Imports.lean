import Lean.Elab.Import
import Lean.Data.Json

/- Read only module headers. This also works without an upstream checkout. -/
open Lean Elab

def main (paths : List String) : IO Unit := do
  for path in paths do
    let src ← IO.FS.readFile path
    let (header, _, messages) ← Parser.parseHeader (Parser.mkInputContext src path)
    if messages.hasErrors || HeaderSyntax.isModule header || !header.raw[1].isNone then
      throw <| IO.userError s!"{path}: expected a plain Lean header with implicit Init"
    let imports := HeaderSyntax.imports header false
    if imports.any (fun i => i.isMeta || i.importAll) then
      throw <| IO.userError s!"{path}: only ordinary imports are supported"
    IO.println (toJson (imports.map fun i => i.module.toString)).compress
