import language.Analysis

open Lean Entalith.Language.Analysis

/-- The launcher supplies one installed catalogue before receiving any
    document. No query can extend the environment. -/
def main : IO Unit := do
  let input ← IO.getStdin
  let out ← IO.getStdout
  let catalogue : Catalogue ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  initSearchPath (← findSysroot)
  let modules := (catalogue.map (·.moduleName.toName)).eraseDups
  let env ← importModules (modules.toArray.map (fun n => {module := n})) {}
  out.putStrLn "ready"
  out.flush
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let query : Query ← IO.ofExcept (Json.parse line >>= fromJson?)
    out.putStrLn (analyze env catalogue query).compress
    out.flush
