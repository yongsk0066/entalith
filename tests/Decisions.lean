import language.Sampling

/- No sampler or transition system. The caller supplies the two endpoints,
   then checks each answer against independently enumerated completions. -/
open Lean Entalith.Search

private def answers : List Answer :=
  [.inconsistent, .conflict, .unique 0, .unique 1, .unique 2, .unique 3]

structure Endpoints where
  seen : List Nat
  pending : List Nat
  deriving FromJson

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected endpoint grid")
  let grid : List Endpoints ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  for row in grid do
    let f : Frontier Nat := ⟨if row.pending.isEmpty then [] else [row.pending], row.seen⟩
    let out := fun (x : Nat) => x / 2
    let results := answers.map fun a =>
      [f.infer out == some a, f.permits out a, f.settled out a]
    IO.println (toJson results).compress
