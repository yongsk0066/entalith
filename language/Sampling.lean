import language.Image
import language.Syntax
import library.sampling.Contract

namespace Entalith.Language.SamplingProfile
open Lean Search Sampling

deriving instance FromJson, ToJson for Taps
deriving instance FromJson, ToJson for Band
deriving instance FromJson, ToJson for World
deriving instance FromJson, ToJson for Scene
deriving instance FromJson, ToJson for Answer
deriving instance ToJson for Ticket
deriving instance ToJson for Work
deriving instance ToJson for Event

def maxWorlds : Nat := 16

/-- A full binary partition has one fewer split than leaves. Allow a pause
    and a resume before every reservation, including the very first one.
    Each reservation also needs a take and a submission. -/
def maxEvents : Nat := 4 * (2 * maxWorlds - 1)

structure Target where
  name : String
  scene : Scene
  budget : Nat
  answer : Answer
  deriving FromJson, ToJson, BEq

structure Model where
  target : Target
  image : Nat
  population : Block
  schedule : Option Block
  screen : Screen
  events : List Event

def counted (n : Nat) (unit : String) : String :=
  s!"{n} {unit}" ++ if n == 1 then "" else "s"

def screenName : Screen → String
  | .symmetric => "symmetric"
  | .directed => "directed"

def hex (b : Nat) : String :=
  (if b < 16 then "0" else "") ++ String.ofList (Nat.toDigits 16 b)

def label : Answer → String
  | .unique b => "unique " ++ hex b
  | .conflict => "conflict"
  | .inconsistent => "inconsistent"

private def byte (pos : Span) (s : String) : Checked Nat := do
  let [x,y] := s.toList | invalid pos "expected two lowercase hex digits"
  let digit := fun c => "0123456789abcdef".toList.idxOf c
  if digit x ≥ 16 || digit y ≥ 16 then invalid pos "expected two lowercase hex digits"
  return 16 * digit x + digit y

private def number (r : Row) (i : Nat) (s : String) : Checked Nat :=
  natural (r.pos i) s 4294967295

private def world (r : Row) : Checked World := do
  let ["world", id, "at", e, "taps", x, y, "ideal", u, v, "byte", b, ";"] := r.words |
    invalid r.span "expected world id at epoch taps x y ideal u v byte hh;"
  let taps := Taps.mk (← number r 5 x) (← number r 6 y) (← number r 8 u) (← number r 9 v)
  return ⟨← number r 3 e, ← number r 1 id, taps, ← byte (r.pos 11) b⟩

private def header (r : Row) (worlds : List World) (expected : Option Target) : Checked Target := do
  let (a, n, tail) ← match r.words.drop 3 with
    | "unique" :: b :: rest => pure (Answer.unique (← byte (r.pos 4) b), 5, rest)
    | "conflict" :: rest => pure (Answer.conflict, 4, rest)
    | "inconsistent" :: rest => pure (Answer.inconsistent, 4, rest)
    | _ => invalid (r.pos 3) "expected unique hh, conflict or inconsistent"
  let ["at", e, "sample", name, "band", l, h, "credits", k, ";"] := tail |
    invalid (r.pos n) "expected at epoch sample export band lo hi credits n;"
  checkName r (n+3) name
  let epoch ← number r (n+1) e
  let lo ← number r (n+5) l
  let hi ← number r (n+6) h
  let budget ← number r (n+8) k
  if let some g := expected then
    if a != g.answer then denied (r.pos 3) s!"expected decision {label g.answer}"
    if epoch != g.scene.epoch then denied (r.pos (n+1)) s!"expected exposure {g.scene.epoch}"
    if name != g.name then denied (r.pos (n+3)) s!"expected sampler {g.name}"
    if lo != g.scene.band.lo then denied (r.pos (n+5)) "lower limit differs from the goal"
    if hi != g.scene.band.hi then denied (r.pos (n+6)) "upper limit differs from the goal"
    if budget != g.budget then denied (r.pos (n+8)) "credit limit differs from the goal"
  return ⟨name, ⟨epoch, ⟨lo,hi⟩, worlds⟩, budget, a⟩

private def event (r : Row) : Checked Event := do
  match r.words with
  | ["pause", "at", epoch, ";"] => return .pause (← number r 2 epoch)
  | ["resume", "at", epoch, ";"] => return .resume (← number r 2 epoch)
  | op :: serial :: "at" :: epoch :: "owner" :: owner :: "head" :: id :: tail =>
    let t := Ticket.mk (← number r 3 epoch) (← number r 1 serial)
      (← number r 5 owner) (← number r 7 id)
    match op, tail with
    | "take", [";"] => return .take t
    | "cancel", [";"] => return .cancel t
    | "split", ["after", n, ";"] => return .submit t (.split (← number r 9 n))
    | "witness", ["returned", v, ";"] => return .submit t (.witness (← number r 9 v))
    | "prune", [";"] => return .submit t .prune
    | "narrow", "keep" :: ids =>
      unless ids.getLast? == some ";" && ids.length ≤ maxWorlds + 1 do
        invalid (r.pos 8) s!"expected keep followed by 0..{maxWorlds} retained IDs and a semicolon"
      let kept ← ids.dropLast.zipIdx.mapM fun (id,i) => number r (i+9) id
      return .submit t (.narrow kept)
    | _, _ => invalid r.span "expected take, cancel, split, witness, prune or narrow"
  | _ => invalid r.span "expected a ticket with serial at epoch owner id head id, pause or resume"

private def steps (doc : Document) (population : String) (jobs : Option String) : Checked Unit := do
  for line in doc.steps do
    match line.form, line.rule with
    | "claim", "calibrate" =>
      unless line.args == [population] do
        invalid (line.source.pos 5) s!"expected calibrate({population})"
    | "claim", "dispatch" =>
      let some name := jobs | invalid (line.source.pos 3) "dispatch needs a schedule"
      unless line.args == [name] do invalid (line.source.pos 5) s!"expected dispatch({name})"
    | "compose", "cover" | "compose", "resolve" =>
      if jobs.isNone then invalid (line.source.pos 3) s!"{line.rule} needs a schedule"
    | "compose", "exclude" => pure ()
    | _, _ => invalid (line.source.pos 3) "expected calibrate, dispatch, cover, resolve or exclude"

/-- Schedules are evidence. Every candidate and the requested decision
    must agree separately with the reviewer, even on the direct route. -/
def read (doc : Document) (input : Option (ImageInput Target)) : Checked Model := do
  let some pop := doc.blocks[0]? | invalid doc.contract.span "missing candidates"
  let ["candidates", name, "{"] := pop.header.words | invalid pop.header.span "expected candidates name {"
  if pop.body.isEmpty || pop.body.size > maxWorlds then
    invalid pop.header.span s!"expected 1..{maxWorlds} worlds"
  let worlds ← pop.body.toList.mapM world
  let target ← header doc.contract worlds (input.map (·.target))
  if let some g := input then
    let expected := g.target.scene.worlds
    if worlds.length != expected.length then denied pop.header.span "candidate count differs from the goal"
    for ((w,want),r) in (worlds.zip expected).zip pop.body.toList do
      if w.id != want.id then denied (r.pos 1) "candidate ID differs from the goal"
      if w.epoch != want.epoch then denied (r.pos 3) "candidate belongs to another exposure"
      if w.taps != want.taps then denied (r.pos 4) "taps or ideal readings differ from the goal"
      if w.byte != want.byte then denied (r.pos 11) "public byte differs from the goal"
  if let some extra := doc.blocks[2]? then invalid extra.header.span "at most one schedule"
  let image := Octets.pack ((input.map (·.image)).getD [])
  let some block := doc.blocks[1]? | do
    steps doc name none
    return ⟨target, image, pop, none, .symmetric, []⟩
  let ["schedule", jobs, "for", group, "using", mode, "{"] := block.header.words |
    invalid block.header.span "expected schedule name for candidates using bound {"
  let screen ← match mode with
    | "symmetric" => pure Screen.symmetric
    | "directed" => pure Screen.directed
    | _ => invalid (block.header.pos 5) "expected symmetric or directed"
  if group != name then invalid (block.header.pos 3) s!"expected candidates {name}"
  if block.body.size > maxEvents then
    invalid block.header.span s!"more than {maxEvents} schedule events"
  let events ← block.body.toList.mapM event
  steps doc name (some jobs)
  unless doc.steps.any (·.rule == "dispatch") do invalid block.header.span "unused schedule"
  return ⟨target, image, pop, some block, screen, events⟩

end Entalith.Language.SamplingProfile
