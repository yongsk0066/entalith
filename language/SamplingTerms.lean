import language.Terms
import language.Sampling

namespace Entalith.Language.Terms
open Lean Audit Search Sampling SamplingProfile

private def world (w : World) :=
  let p := w.taps
  let taps := mkApp4 (mkConst ``Taps.mk) (mkRawNatLit p.x) (mkRawNatLit p.y)
    (mkRawNatLit p.u) (mkRawNatLit p.v)
  mkApp4 (mkConst ``World.mk) (mkRawNatLit w.epoch) (mkRawNatLit w.id) taps (mkRawNatLit w.byte)

private def scene (q : Scene) : Expr :=
  let band := mkApp2 (mkConst ``Band.mk) (mkRawNatLit q.band.lo) (mkRawNatLit q.band.hi)
  mkApp3 (mkConst ``Scene.mk) (mkRawNatLit q.epoch) band (list ``World (q.worlds.map world))

private def image (g : Target) (packed : Nat) :=
  mkApp2 (mkConst ``Image.mk) (masks (ascii g.name)) (mkRawNatLit packed)

private def ticket (t : Ticket) :=
  mkApp4 (mkConst ``Ticket.mk) (mkRawNatLit t.epoch) (mkRawNatLit t.serial)
    (mkRawNatLit t.owner) (mkRawNatLit t.subject)

private def work : Work → Expr
  | .split n => mkApp (mkConst ``Work.split) (mkRawNatLit n)
  | .narrow ids => mkApp (mkConst ``Work.narrow) (masks ids)
  | .prune => mkConst ``Work.prune
  | .witness value => mkApp (mkConst ``Work.witness) (mkRawNatLit value)

private def job : Event → Expr
  | .take t => mkApp (mkConst ``Event.take) (ticket t)
  | .cancel t => mkApp (mkConst ``Event.cancel) (ticket t)
  | .submit t w => mkApp2 (mkConst ``Event.submit) (ticket t) (work w)
  | .pause e => mkApp (mkConst ``Event.pause) (mkRawNatLit e)
  | .resume e => mkApp (mkConst ``Event.resume) (mkRawNatLit e)

private def answer : Answer → Expr
  | .unique v => mkApp (mkConst ``Answer.unique) (mkRawNatLit v)
  | .conflict => mkConst ``Answer.conflict
  | .inconsistent => mkConst ``Answer.inconsistent

def sampling (g : Target) (packed : Nat) : Judgment :=
  let text := s!"{label g.answer} at {g.scene.epoch} from {g.name} over {counted g.scene.worlds.length "candidate"}"
  ⟨text, mkApp3 (mkConst ``Contract) (image g packed) (scene g.scene) (answer g.answer)⟩

/-- The two proof routes have different intermediate types. Only the final
    result drops the schedule and credit policy from the statement. -/
def sampleRule (m : SamplingProfile.Model) (step : Step) : Result Application := do
  let g := m.target
  let i := image g m.image
  let q := scene g.scene
  let a := answer g.answer
  let n := mkRawNatLit g.budget
  let es := list ``Event (m.events.map job)
  let mode := mkConst (match m.screen with
    | .symmetric => ``Screen.symmetric
    | .directed => ``Screen.directed)
  let jobs := mkApp3 (mkConst ``Schedule.mk) n mode es
  let ready : Judgment := ⟨s!"Calibrated {g.name} at {g.scene.epoch}", mkApp2 (mkConst ``Ready) i q⟩
  let trace : Judgment := ⟨s!"Recorded {counted m.events.length "event"} within {counted g.budget "credit"} using {screenName m.screen}",
    mkApp2 (mkConst ``Recorded) q jobs⟩
  let bounds : Judgment := ⟨s!"Feasible coverage at {g.scene.epoch}", mkApp3 (mkConst ``Sampling.Evidence) i q jobs⟩
  let goal := sampling g m.image
  let test := fun (why : String) (expr : Expr) => Condition.mk step.line why expr .denied
  match step.rule with
  | "calibrate" =>
    return { name := ``calibrate, premises := [], conclusion := ready
             cost := 5 + 4 * g.scene.worlds.length
             conditions := #[test "sampler or calibration failed" (mkApp2 (mkConst ``accepts) i q)]
             build := fun _ => mkApp3 (mkConst ``calibrate) i q reflTrue }
  | "dispatch" =>
    return { name := ``dispatch, premises := [], conclusion := trace
             cost := 5 + 6 * m.events.length
             conditions := #[test "schedule refused" (mkApp2 (mkConst ``submitted) q jobs)]
             build := fun _ => mkApp3 (mkConst ``dispatch) q jobs reflTrue }
  | "cover" =>
    return { name := ``cover, premises := [("calibration",ready), ("schedule",trace)]
             conclusion := bounds, cost := 7
             build := fun args => mkApp5 (mkConst ``cover) i q jobs args[0]! args[1]! }
  | "resolve" =>
    let enough := mkApp3 (mkConst ``decisive) q jobs a
    return { name := ``Sampling.resolve, premises := [("coverage",bounds)], conclusion := goal, cost := 8
             conditions := #[⟨step.line, "decision is open", enough, .pending⟩,
               test "requested decision differs" (mkApp3 (mkConst ``matchesAnswer) q jobs a)]
             build := fun args => mkAppN (mkConst ``Sampling.resolve) #[i,q,jobs,a,args[0]!,reflTrue] }
  | "exclude" =>
    return { name := ``exclude, premises := [("calibration",ready)], conclusion := goal, cost := 6
             conditions := #[test "direct exclusion failed" (mkApp2 (mkConst ``excludes) q a)]
             build := fun args => mkApp5 (mkConst ``exclude) i q a args[0]! reflTrue }
  | _ => throw ⟨.invalid, step.line, "unsupported sampling rule"⟩

end Entalith.Language.Terms
