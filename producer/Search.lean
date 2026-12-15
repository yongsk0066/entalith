import language.Sampling

/- Optional producer. The verifier receives ordinary source and must
   reconstruct the proof without importing this file or trusting its output. -/
open Lean Entalith Entalith.Language SamplingProfile Search Sampling

namespace Producer

deriving instance FromJson for Screen

structure Request where
  input : ImageInput Target
  resume : Option String
  owner : Nat
  limit : Nat
  strategy : String
  screen : Option Screen
  deriving FromJson

private def ticket (t : Ticket) :=
  s!"{t.serial} at {t.epoch} owner {t.owner} head {t.subject}"

private def command : Event → String
  | .take t => "take " ++ ticket t
  | .cancel t => "cancel " ++ ticket t
  | .pause e => s!"pause at {e}"
  | .resume e => s!"resume at {e}"
  | .submit t (.split n) => s!"split {ticket t} after {n}"
  | .submit t (.witness v) => s!"witness {ticket t} returned {v}"
  | .submit t .prune => "prune " ++ ticket t
  | .submit t (.narrow ids) =>
    s!"narrow {ticket t} keep" ++ String.join (ids.map fun i => s!" {i}")

private def source (g : Target) (screen : Screen) (es : Option (Array Event)) : String :=
  let q := g.scene
  let data := q.worlds.map fun w =>
    s!"  world {w.id} at {w.epoch} taps {w.taps.x} {w.taps.y} " ++
    s!"ideal {w.taps.u} {w.taps.v} byte {hex w.byte};"
  let contract := s!"contract answer = {label g.answer} at {q.epoch} sample {g.name} " ++
    s!"band {q.band.lo} {q.band.hi} credits {g.budget};"
  let jobs := match es with
    | none => []
    | some rows => ["", "schedule jobs for frame using " ++ screenName screen ++ " {"] ++
      (rows.toList.map fun e => "  " ++ command e ++ ";") ++ ["}"]
  let route := if es.isSome then
      ["claim path using dispatch(jobs);", "compose bounds using cover(measured, path);",
       "compose decision using resolve(bounds);"]
    else ["compose decision using exclude(measured);"]
  String.intercalate "\n" (["module Draft;", "import sampling;", contract, "", "candidates frame {"] ++
    data ++ ["}"] ++ jobs ++ ["", "claim measured using calibrate(frame);"] ++
    route ++ ["conclude decision;", ""])

/-- Re-read and replay the saved events. A saved state or approval from
    another process would not be a usable authority here. -/
private def restart (r : Request) (q : Scene) (l : Limit) :
    Except String (Screen × State World × Array Event) := do
  let some text := r.resume | do
    let mode := r.screen.getD .directed
    return (mode, start (q.space mode) l, #[])
  let doc ← (parseDocument text).mapError (·.detail)
  unless doc.profile == .sampling do throw "expected a sampling contract"
  let m ← (SamplingProfile.read doc (some r.input)).mapError (·.detail)
  discard ((proofPlan doc).mapError (·.detail))
  if r.screen.any (· != m.screen) then throw "screening rule differs from the saved schedule"
  let d := q.space m.screen
  let .ok s := run d l (start d l) m.events | throw "invalid saved schedule"
  unless s.control.paused do throw "the saved schedule is not paused"
  let .ok active := step d l s (.resume l.epoch) | throw "cannot resume"
  return (m.screen, active, m.events.toArray.push (.resume l.epoch))

/-- A singleton uses the decoded evaluator, independently of the arithmetic
    result used to check the returned ticket. Screening uses only the ideals. -/
private def select (c : Wasm.Code) (mem : Wasm.Memory) (d : Space World)
    (xs : List World) (early hasWitness : Bool) : Except String (Work × Option (Nat × Nat)) := do
  let x :: rest := xs | throw "empty region"
  -- Prefer an exact first witness when the head can survive. If the
  -- head is excluded, narrow the entire group before spending a split.
  if early && (hasWitness || !d.screen x) then
    let retained := xs.filter d.screen
    if retained.length < xs.length then return (.narrow (retained.map d.key), none)
  unless rest.isEmpty do return (.split 1, none)
  let .returned v _ := Wasm.invoke c mem c.bound (input x.taps.x) (input x.taps.y) |
    throw "no normal return from sampler"
  return (if d.accepts v.val then .witness v.val else .prune, some (x.id, v.val))

def propose (r : Request) : Except String Json := do
  let g := r.input.target
  let q := g.scene
  let i : Image := ⟨ascii g.name, Octets.pack r.input.image⟩
  unless accepts i q do throw "check the image, candidate IDs, observation and calibration"
  if r.strategy == "direct" then
    if r.resume.isSome then throw "direct exclusion cannot resume a schedule"
    if r.screen.isSome then throw "direct exclusion has no screening rule"
    return Json.mkObj [("source",toJson (source g .symmetric none)), ("calls",Json.arr #[])]
  let some mod := Wasm.decodeModule i.name i.packed | throw "cannot decode sampler"
  let some mem := Wasm.instantiate mod | throw "cannot start sampler"
  let early := r.strategy == "early"
  unless early || r.strategy == "complete" do throw "unknown strategy"
  let l : Limit := ⟨q.epoch,g.budget⟩
  let (screen, initialState, prior) ← restart r q l
  let d := q.space screen
  let mut s := initialState
  let mut events := prior
  let mut calls := #[]
  for _ in [:min r.limit s.control.credit] do
    if early && s.work.settled d.output g.answer then break
    let some xs := s.work.queue.head? | break
    let some key := s.work.front d | throw "empty queue head"
    let t : Ticket := ⟨l.epoch, l.budget - s.control.credit + 1, r.owner, key⟩
    let .ok granted := step d l s (.take t) | throw "reservation failed"
    let (job,call) ← select mod.code mem d xs early (!s.work.seen.isEmpty)
    if let some result := call then calls := calls.push result
    let .ok next := step d l granted (.submit t job) | throw "work result refused"
    events := (events.push (.take t)).push (.submit t job)
    s := next
  if !s.work.queue.isEmpty && !(early && s.work.settled d.output g.answer) then
    let .ok paused := step d l s (.pause q.epoch) | throw "pause refused"
    events := events.push (.pause q.epoch)
    s := paused
  if events.size > maxEvents then
    throw s!"schedule exceeds {maxEvents} events, start a fresh derivation"
  return Json.mkObj [("source",toJson (source g screen (some events))), ("calls",toJson calls),
    ("remaining",toJson s.control.credit), ("paused",toJson s.control.paused)]

end Producer

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected request file")
  let r ← IO.ofExcept (Json.parse (← IO.FS.readFile file) >>= fromJson?)
  let answer := match Producer.propose r with
    | .ok result => result
    | .error why => Json.mkObj [("error",toJson why)]
  IO.println answer.compress
