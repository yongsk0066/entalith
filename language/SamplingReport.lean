import language.Sampling
import library.search.Retention

/- Advisory explanations. The only way to approve a result is to check the
   applications from SamplingTerms at the independently selected root. -/
namespace Entalith.Language.SamplingProfile
open Lean Search Sampling

private def ids (xs : List World) := xs.map World.id

private def byteList (xs : List World) : String :=
  String.intercalate ", " (xs.map fun x => s!"{x.id}={hex x.byte}")

private def decision (s : State World) (requested : Answer) : String := Id.run do
  if let some t := s.control.lease then
    return s!"outstanding ticket {t.serial} owned by {t.owner} for candidate {t.subject}"
  if let some a := s.work.infer World.byte then return label a
  if !s.work.permits World.byte requested then
    return s!"bounds rule out {label requested}, upper [{byteList s.work.upper}]"
  let x :: _ := s.work.seen | return "unresolved, no feasible witness yet"
  let some y := s.work.queue.flatten.find? (·.byte != x.byte) | return "unresolved"
  return s!"unresolved, candidate {x.id} gives {hex x.byte} but pending candidate {y.id} could give {hex y.byte}"

private def describe (s : State World) (requested : Answer) : String :=
  let mode := if s.control.paused then "paused" else "running"
  s!"{mode}, {counted s.control.credit "credit"} left, seen [{byteList s.work.seen}], pending {ids s.work.queue.flatten}, {decision s requested}"

private def snapshot (requested : Answer) (s : State World) : Json :=
  let c := s.control
  Json.mkObj [("credits",toJson c.credit), ("completed",toJson c.finished),
    ("cancelled",toJson c.cancelled), ("lease",toJson c.lease), ("paused",toJson c.paused),
    ("seen",toJson (ids s.work.seen)), ("pending",toJson (s.work.queue.map ids)),
    ("upper",toJson (ids s.work.upper)), ("detail",toJson (describe s requested))]

private def refused (l : Limit) (s : State World) (r : Row) (why : Denial) : Span × String :=
  match why with
  | .stale =>
    let i := if r.words.length == 4 then 2 else 3
    (r.pos i, s!"stale epoch, expected {l.epoch}, received {r.words[i]?.getD "?"}")
  | .occupied => (r.pos 0, "cancel or finish the current lease first")
  | .stopped => (r.pos 0, "the queue is paused")
  | .running => (r.pos 0, "the queue is already running")
  | .empty => (r.pos 0, "no pending region to reserve")
  | .exhausted => (r.pos 0, s!"{counted l.budget "credit"} spent, cancellation gives no refund")
  | .unowned => (r.pos 1, "no live ticket, cancelled or completed work cannot return")
  | .wrongSerial => (r.pos 1, s!"expected fresh ticket {l.budget - s.control.credit + 1}")
  | .wrongSubject =>
    let first := s.work.queue.flatten.head?.map World.id
    (r.pos 7, s!"wrong region, expected head {first.getD 0}")
  | .wrongTicket => Id.run do
    let some t := s.control.lease | return (r.pos 1, "no active lease")
    if r.words[1]? != some (toString t.serial) then
      return (r.pos 1, s!"retired or wrong ticket, live ticket is {t.serial}")
    if r.words[5]? != some (toString t.owner) then
      return (r.pos 5, s!"ticket {t.serial} belongs to owner {t.owner}")
    return (r.pos 7, s!"ticket {t.serial} belongs to region headed by {t.subject}")

private def failure (d : Space World) (l : Limit) (s : State World)
    (r : Row) (why : Failure) : Span × String :=
  let region := s.work.queue.headD []
  match why with
  | .refused err => refused l s r err
  | .noRegion => (r.span, "no region to complete")
  | .splitPoint => (r.pos 9, s!"both pieces must be nonempty, region size {region.length}")
  | .retention =>
    (r.pos 8, s!"keep exactly {survivors d s}, every discarded candidate needs exclusion")
  | .feasible =>
    (r.pos 0, s!"prune would discard feasible candidates {ids (region.filter d.hit)}")
  | .singleton => (r.pos 0, "a witness requires a singleton region, split it first")
  | .wrongValue =>
    let actual := region.head?.map d.result
    (r.pos 9, s!"claimed return {r.words[9]?.getD "?"}, sampler returns {actual.getD 0}")
  | .outside => (r.pos 9, "the actual return is outside the observed band")

private def domainIssue (doc : Document) (m : Model) : Option (Span × String) := Id.run do
  let q := m.target.scene
  if q.band.lo > q.band.hi || q.band.hi > 510 then
    let i := if doc.contract.words[3]? == some "unique" then 10 else 9
    return some (doc.contract.pos i, "expected an ordered band of half codes in 0..510")
  let mut seen := []
  for (w,r) in q.worlds.zip m.population.body.toList do
    if seen.contains w.id then return some (r.pos 1, s!"duplicate candidate ID {w.id}")
    seen := w.id :: seen
    if w.epoch != q.epoch then return some (r.pos 3, s!"expected exposure {q.epoch}")
    if !valid w.taps then
      for (x,u,i) in [(w.taps.x,w.taps.u,5), (w.taps.y,w.taps.v,6)] do
        if x > 255 then return some (r.pos i, s!"input {x} outside 0..255 whole codes")
        if u > 1020 then return some (r.pos (i+3), s!"ideal {u} outside 0..1020 quarter codes")
        if u > 4*x+1 || 4*x > u+1 then
          return some (r.pos (i+3), s!"ideal {u} differs from {4*x} by more than one quarter code")
  return none

structure Inspection where
  summary : String
  state : Option (State World) := none
  records : Array Json := #[]
  issue : Option (Span × String) := none

private def direct (m : Model) : Inspection := Id.run do
  let q := m.target.scene
  let feasible := q.worlds.filter q.exact.hit
  let f : Frontier World := ⟨[],feasible⟩
  let result := (f.infer World.byte).map label
  let text := s!"direct, feasible [{byteList feasible}], {result.getD "unresolved"}"
  if let .unique b := m.target.answer then
    for (w,r) in q.worlds.zip m.population.body.toList do
      if w.byte != b && q.exact.hit w then
        return {summary := text, issue := some (r.pos 11, s!"feasible rival {w.id} yields {hex w.byte}")}
  return {summary := text}

/-- Both the CLI and the editor display the same transition and never
    execute a second, client-specific implementation of the scheduler. -/
def inspect (doc : Document) (m : Model) : Inspection := Id.run do
  if let some issue := domainIssue doc m then
    return {summary := issue.2, issue := some issue}
  let some b := m.schedule | return direct m
  let q := m.target.scene
  let d := q.space m.screen
  let l : Limit := ⟨q.epoch,m.target.budget⟩
  let mut s := start d l
  let mut rows := #[]
  for (e,r) in m.events.zip b.body.toList do
    let common := [("span", location r.span), ("operation",toJson (r.words.headD "")),
                   ("event", toJson e), ("before",snapshot m.target.answer s)]
    match step d l s e with
    | .error why =>
      let issue := failure d l s r why
      let record := Json.mkObj (("refusal", toJson issue.2) :: common)
      return {summary := issue.2, state := some s, records := rows.push record, issue := some issue}
    | .ok next =>
      rows := rows.push (Json.mkObj (("after",snapshot m.target.answer next) :: common))
      s := next
  return {summary := describe s m.target.answer, state := some s, records := rows}

/-- An advisory edit for a refused survivor list. Replay the entire schedule
    under the same image, screen, owner, credits and requested answer. Never
    issue an edit for a different failure at the same source position. -/
def retention? (m : Model) (info : Inspection) : Option Json := do
  guard (info.issue.isSome && !info.records.isEmpty)
  let s ← info.state
  let i := info.records.size - 1
  let r ← (← m.schedule).body[i]?
  let e ← m.events[i]?
  let .submit ticket (.narrow _) := e | none
  let g := m.target
  let space := g.scene.space m.screen
  let .error .retention := step space ⟨g.scene.epoch, g.budget⟩ s e | none
  let kept := survivors space s
  let events := m.events.set i (.submit ticket (.narrow kept))
  guard (accepts ⟨ascii g.name, m.image⟩ g.scene)
  guard (matchesAnswer g.scene ⟨g.budget, m.screen, events⟩ g.answer)
  return Json.mkObj [("line", toJson r.span.line), ("keep", toJson kept)]

def inspectView (m : Model) (info : Inspection) : Json :=
  let q := m.target.scene
  let rows := (q.worlds.zip m.population.body.toList).map fun (w,r) =>
    let test := if !valid w.taps then "invalid calibration"
      else if m.schedule.isNone then s!"direct check at {rounded w.taps} half codes"
      else
        let keep := if possible m.screen q.band w.taps then
          "interval admits an even return in the band, retain"
        else "no even return in the intersection, may exclude"
        s!"ideal {w.taps.u + w.taps.v} eighths (-{m.screen.down}, +6), {keep}"
    let detail := s!"{w.id} gives {hex w.byte}, {test}"
    Json.mkObj [("span",location r.span), ("detail",toJson detail)]
  let route := if m.schedule.isSome then "scheduled" else "direct"
  let limit : Limit := ⟨q.epoch, m.target.budget⟩
  let charges := info.state.map fun s => (view limit s.control).issued
  Json.mkObj [("route",toJson route), ("charges",toJson charges), ("budget",toJson limit.budget),
    ("summary",toJson info.summary), ("candidates",toJson rows),
    ("records",Json.arr info.records), ("final",toJson (info.state.map (snapshot m.target.answer)))]

def diagnose (doc : Document) (m : Model) (rule : String) : Span × String := Id.run do
  let info := inspect doc m
  if rule == "calibrate" then
    if let some err := domainIssue doc m then return err
    let pos := doc.contract.pos (if doc.contract.words[3]? == some "unique" then 8 else 7)
    let some mod := Wasm.decodeModule (ascii m.target.name) m.image |
      return (pos, "image does not decode for the selected export and ABI")
    if !recognizes mod.code then return (pos, "decoded body does not establish the supported masked sum")
    return (pos, "sampler cannot be instantiated")
  if let some issue := info.issue then return issue
  if rule == "resolve" then
    let last := m.schedule.bind fun b => b.body.back?.orElse fun _ => some b.header
    return (last.map (·.span) |>.getD doc.contract.span, info.summary)
  return (doc.contract.pos 3, info.summary)

end Entalith.Language.SamplingProfile
