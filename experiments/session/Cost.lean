import audit.Kernel
open Lean Entalith.Audit

/-- Start every trial at the proof term, without an imported reference
    kernel. The suffix path must pay for rechecking the prefix theorem. -/
private def trial (env : Environment) (n j : Nat) (route : String) : IO Json := do
  let name := if route == "save" then (s!"save{n}").toName else (s!"{route}{n}_{j}").toName
  let some (.thmInfo th) := env.find? name | throw (IO.userError s!"missing {name}")
  let start ← IO.monoNanosNow
  let .ok deps := dependencies env (th.type.getUsedConstants ++ th.value.getUsedConstants) |
    throw (IO.userError "incomplete closure")
  unless (forbiddenAxioms deps).isEmpty do throw (IO.userError "unexpected axiom")
  unless deps.contains (s!"save{n}").toName == (route == "part") do
    throw (IO.userError "wrong prefix dependency")
  let collected ← IO.monoNanosNow
  let k ← replayClosure deps
  let replayed ← IO.monoNanosNow
  checkTerm k th.type th.value
  let stop ← IO.monoNanosNow
  return Json.mkObj [("route", toJson route), ("length", toJson n), ("variant", toJson j),
    ("declarations", toJson deps.size), ("collect_ns", toJson (collected-start)),
    ("replay_ns", toJson (replayed-collected)), ("term_ns", toJson (stop-replayed)),
    ("total_ns", toJson (stop-start))]

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `Suffixes}] {}
  for j in [:5] do
    for n in [10,64,124] do
      let some clean := env.find? (s!"full{n}_{j}").toName | throw (IO.userError "missing full proof")
      let some saved := env.find? (s!"part{n}_{j}").toName | throw (IO.userError "missing continuation")
      unless clean.type == saved.type do throw (IO.userError "different root types")
      let pair := if (n/2+j)%2 == 0 then ["full","part"] else ["part","full"]
      let routes := if j == 1 || j == 2 then "save" :: pair else pair ++ ["save"]
      for route in routes do
        IO.println (← trial env n j route).compress
        (← IO.getStdout).flush
