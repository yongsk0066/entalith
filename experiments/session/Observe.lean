import experiments.session.Fair
import Lean.Data.Json

/- Check the pending keys recorded after each Python call. Recover the
   streak here. The recorder never supplies a turn count or a Move. -/
namespace Entalith.Service
open Lean

deriving instance DecidableEq for Queue

structure Event where
  op : String
  key : Nat
  pending : List Nat
  deriving FromJson

structure Trace where
  initial : List Nat
  events : List Event
  deriving FromJson

structure Step (key : Nat) (q : Queue) where
  after : Queue
  cost : Nat
  move : Move key q cost after

private def step (key : Nat) (q : Queue) (event : Event) : Option (Step key q) := do
  let xs := q.keys
  let k := event.key
  let s := q.streak
  guard (k != 0)
  if event.op == "submit" then
    if k ∈ xs then return ⟨q, 0, .replace q⟩
    if room : xs.length < 33 then
      return ⟨⟨xs ++ [k], s⟩, 0, .append xs s k room⟩
    none
  if other : k ≠ key then
    let i := xs.idxOf k
    let l := xs.take i
    let r := xs.drop (i+1)
    if event.op == "drop" then
      if eq : q = (⟨l ++ k :: r, s⟩ : Queue) then
        return ⟨⟨l ++ r, s⟩, 0, eq.symm ▸ Move.drop l r s k other⟩
    guard (event.op == "serve")
    if eq : q = (⟨k :: r, s⟩ : Queue) then
      return ⟨⟨r, 0⟩, 1, eq.symm ▸ Move.first r s k other⟩
    if room : s < 4 then
      if let h :: t := l then
        if eq : q = (⟨h :: (t ++ k :: r), s⟩ : Queue) then
          return ⟨⟨h :: (t ++ r), s+1⟩, 1, eq.symm ▸ Move.promote h t r s k other room⟩
  none

structure History (key : Nat) (q : Queue) where
  last : Queue
  turns : Nat
  trace : Wait key q turns last

private def replay (key : Nat) (q : Queue) : List Event → Option (History key q)
  | [] => some ⟨q, 0, .stop q⟩
  | e :: es => do
    let j ← step key q e
    guard (j.after.keys == e.pending)
    let rest ← replay key j.after es
    return ⟨rest.last, j.cost + rest.turns, .next j.move rest.trace⟩

/-- Zero is reserved to validate every operation, including the last dispatch.
    Each initial key must be served, even if its queued text changes. -/
def check (input : Trace) : Option (List {n : Nat // n ≤ 160}) := do
  let q : Queue := ⟨input.initial, 0⟩
  guard (!q.keys.isEmpty && !q.keys.contains 0 && q.keys.Nodup)
  let full ← replay 0 q input.events
  guard full.last.keys.isEmpty
  if fits : q.keys.length ≤ 33 then
    let mut counts := []
    for h : key in q.keys do
      let before := input.events.takeWhile fun e => !(e.op == "serve" && e.key == key)
      let t ← replay key q before
      counts := (⟨t.turns, bounded fits t.trace h⟩ : {n : Nat // n ≤ 160}) :: counts
    return counts.reverse
  none

end Entalith.Service

open Lean Entalith.Service

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a file of scheduler traces")
  for line in ← IO.FS.lines path do
    let input : Trace ← IO.ofExcept (Json.parse line >>= fromJson?)
    IO.println (toJson ((check input).map fun rows => rows.map Subtype.val)).compress
