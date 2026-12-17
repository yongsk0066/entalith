import language.AddressInput
import language.Ground
import audit.Assemble

/- The address judgment depends on a separately installed, pinned module.
   Its names are fixed here. The frontend imports only the data model. -/
namespace Entalith.Language.Addr
open Lean Audit Address

private def integer : Int → Expr
  | .ofNat n => mkApp (mkConst ``Int.ofNat) (mkRawNatLit n)
  | .negSucc n => mkApp (mkConst ``Int.negSucc) (mkRawNatLit n)

private def pointExpr (p : Point) :=
  mkApp2 (mkConst ``Point.mk) (integer p.x) (integer p.y)

private def rowExpr (e : Occurrence) :=
  mkApp6 (mkConst ``Occurrence.mk) (mkRawNatLit e.tag) (mkRawNatLit e.start)
    (mkRawNatLit e.finish) (pointExpr e.jump) (mkRawNatLit e.weight) (pointExpr e.dual)

private def cutExpr (a : Cut) :=
  mkApp5 (mkConst ``Cut.mk) (mkRawNatLit a.source) (mkRawNatLit a.slot)
    (mkRawNatLit a.left) (mkRawNatLit a.right) (mkRawNatLit a.price)

private def axisExpr (a : Axis) :=
  mkApp3 (mkConst ``Axis.mk) (Terms.masks a.groups)
    (Terms.list ``Cut (a.arcs.map cutExpr)) (mkRawNatLit a.mask)

private def input (r : Address.Request) :=
  mkAppN (mkConst ``Address.Request.mk)
    #[mkRawNatLit r.revision, mkRawNatLit r.build, mkRawNatLit r.run, mkRawNatLit r.anchor,
      mkRawNatLit r.excess, Terms.list ``Point (r.positions.map pointExpr),
      Terms.list ``Occurrence (r.rows.map rowExpr), axisExpr r.x, axisExpr r.y,
      mkRawNatLit r.both, Terms.masks r.erasures]

private def proof (w : Address.Proof) :=
  mkApp2 (mkConst ``Address.Proof.mk) (Terms.masks w.reps)
    (Terms.list ``Int (w.alternative.map integer))

private def query (q : Address.Query) :=
  mkApp2 (mkConst ``Address.Query.mk) (mkRawNatLit q.vertex)
    (mkConst (if q.fixed then ``Bool.true else ``Bool.false))

def premise (r : Address.Request) : Judgment :=
  ⟨s!"Run {r.run} from {r.anchor} at excess {r.excess}",
    mkApp (mkConst `Entalith.Address.Valid) (input r)⟩

def head := `Entalith.Address.Contract

def goal (e : Address.Expectation) : Judgment :=
  let r := e.request
  let state := if e.query.fixed then "Fixed" else "Movable"
  ⟨s!"{state} vertex {e.query.vertex} from {r.anchor} at excess {r.excess} in run {r.run}",
    mkApp2 (mkConst head) (input r) (query e.query)⟩

def certificate (g : Graph) (line : Nat) : Application :=
  let r := input g.data
  let w := proof g.x
  let t := proof g.y
  let check := fun axis evidence => mkApp2 (mkConst `Entalith.Address.Slice.accepts)
    (mkApp2 (mkConst `Entalith.Address.slice) r (mkConst axis)) evidence
  let name := `Entalith.Address.certify
  let yes := Terms.reflTrue
  { name
    premises := []
    conclusion := premise g.data
    cost := 8
    conditions := #[
      ⟨line, "invalid revision, request dimensions or row tags", mkApp (mkConst `Entalith.Address.shape) r, .denied⟩,
      ⟨g.xLine, "x axis fails balance, grouping, directed arcs, cuts or rival", check ``Bool.false w, .denied⟩,
      ⟨g.yLine, "y axis fails balance, grouping, directed arcs, cuts or rival", check ``Bool.true t, .denied⟩,
      ⟨g.bothLine, "intersection or erased cells differ", mkApp (mkConst `Entalith.Address.returned) r, .denied⟩]
    build := fun _ => mkAppN (mkConst name) #[r, w, t, yes, yes, yes, yes] }

def locate (e : Address.Expectation) (line : Nat) : Application :=
  let r := input e.request
  let q := query e.query
  let name := `Entalith.Address.locate
  { name
    premises := [("graph", premise e.request)]
    conclusion := goal e
    cost := 5
    conditions := #[⟨line, "selected status differs from the two-axis mask",
      mkApp2 (mkConst `Entalith.Address.matchesQuery) r q, .denied⟩]
    build := fun prior => mkApp4 (mkConst name) r q prior[0]! Terms.reflTrue }

end Entalith.Language.Addr
