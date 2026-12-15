import language.Infer

/- Exhaust every two-bit proposal, including the other valid witnesses.
   A hint must leave the exact recipe or exact first open premise unchanged. -/
open Lean Entalith.Observation Entalith.Language.Infer

private def trial (s : Source) : IO Json := do
  let clean := propose s none
  let answer := clean.toOption.map Prod.fst
  if let some r := answer then
    unless r.subject == s && accepts s r.value r.witness do
      throw (IO.userError "proposed evidence fails its checker")
  let mut hints := #[]
  if s.inputs == 2 then
    for v in [:2] do
      for x in [:4] do
        for m in [:4] do hints := hints.push (⟨s, v, x, [m]⟩ : Recipe)
  if let some r := answer then
    hints := hints ++ #[r, {r with input := r.input ||| (1 <<< s.inputs)},
      {r with mix := r.mix.map (· ||| (1 <<< s.equations.length))},
      {r with value := r.value ||| (1 <<< s.project.rows.length)},
      {r with mix := r.mix ++ [0]}, {r with subject := {s with epoch := s.epoch + 1}}]
  let mut hits := 0
  for h in hints do
    match clean, propose s (some h) with
    | .error e, .error f => unless e == f do throw (IO.userError "changed first failure")
    | .ok (expected, false), .ok (actual, hit) =>
      unless actual == expected && (hit == (h == expected)) do
        throw (IO.userError "hint changed recipe or hit")
      if hit then hits := hits + 1
    | _, _ => throw (IO.userError "hint changed verdict")
  let reason := match clean with
    | .ok _ => ""
    | .error why => why
  return Json.mkObj [("recipe", toJson answer), ("hits", toJson hits),
    ("proposals", toJson hints.size), ("reason", toJson reason)]

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected data")
  let systems : List Source ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  for s in systems do IO.println (← trial s).compress
