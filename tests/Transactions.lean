import language.Sampling

/- A second instantiation with plain natural numbers. An independent
   enumerator supplies reachable histories and proposed next actions. -/
open Lean Entalith.Search

deriving instance FromJson for Ticket
deriving instance FromJson for Work
deriving instance FromJson for Event

private def space : Space Nat where
  worlds := [1,2,3]
  key := id
  result := id
  accepts := fun x => x != 3
  screen := fun x => x < 3
  output := fun x => if x == 3 then 17 else 0

private def limit : Limit := ⟨17,3⟩

private def snapshot (s : State Nat) : Json :=
  let c := s.control
  Json.arr #[toJson c.credit, toJson c.lease, toJson c.paused, toJson c.finished,
    toJson c.cancelled, toJson s.work.queue, toJson s.work.seen]

structure Grid where
  commands : Array Event
  paths : List (List Nat)
  deriving FromJson

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected test grid")
  let g : Grid ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  let get := fun (i : Nat) => match g.commands[i]? with
    | some e => (pure e : IO Event)
    | none => throw (IO.userError "bad event index")
  for path in g.paths do
    let .ok s := run space limit (start space limit) (← path.mapM get) |
      throw (IO.userError "unreachable test state")
    let before := (snapshot s).compress
    let mut transitions := #[]
    for e in g.commands do
      let (accepted,next) := attempt space limit s e
      if accepted.isNone then
        unless before == (snapshot next).compress do
          throw (IO.userError "refusal changed the machine state")
        transitions := transitions.push Json.null
      else
        transitions := transitions.push (snapshot next)
    IO.println (Json.arr #[snapshot s,Json.arr transitions]).compress
