import language.AddressTerms
import experiments.projects.Ground

/- Inspect every argument of the actual proposition, including all repeated
   rows, directional slots and the execution stamp. No report strings. -/
namespace AddressReadback
open Lean Entalith.Language Entalith.Address Readback

-- String literals compute via String.ofList in an empty kernel. Construct
-- the last components explicitly, so the replay sees that dependency.
private theorem distinct (base : Name) (a b : List Char)
    (diff : (String.ofList a).utf8ByteSize ≠ (String.ofList b).utf8ByteSize) :
    Name.str base (String.ofList a) ≠ Name.str base (String.ofList b) :=
  fun eq => diff (congrArg String.utf8ByteSize (Name.str.inj eq).2)

private def tag {α : Type} (yes no : Name) (a b : α) (k : Name) : Option α :=
  if k = yes then some a else if k = no then some b else none

private theorem yes_tag {α : Type} (m n : Name) (a b : α) : tag m n a b m = some a := by
  simp [tag]

private theorem no_tag {α : Type} {m n : Name} (h : n ≠ m) (a b : α) : tag m n a b n = some b := by
  simp [tag, h]

private def integer : Expr → Option Int
  | .app (.const k []) x => do
    let i ← number x
    tag ``Int.ofNat ``Int.negSucc (Int.ofNat i) (Int.negSucc i) k
  | _ => none

private def signed : Int → Expr
  | .ofNat n => .app (.const ``Int.ofNat []) (mkRawNatLit n)
  | .negSucc n => .app (.const ``Int.negSucc []) (mkRawNatLit n)

private theorem integer_round (n : Int) : integer (signed n) = some n := by
  have diff : ``Int.negSucc ≠ ``Int.ofNat :=
    distinct ``Int ['n','e','g','S','u','c','c'] ['o','f','N','a','t'] (by decide)
  cases n with
  | ofNat i => exact yes_tag ``Int.ofNat ``Int.negSucc (Int.ofNat i) (Int.negSucc i)
  | negSucc i => exact no_tag diff (Int.ofNat i) (Int.negSucc i)

private def point : Expr → Option Point
  | .app (.app (.const n []) x) y => do
    guard (n = ``Point.mk)
    return ⟨← integer x, ← integer y⟩
  | _ => none

private def pointExpr (d : Point) : Expr :=
  .app (.app (.const ``Point.mk [])
    (signed d.x)) (signed d.y)

private theorem point_round (d : Point) : point (pointExpr d) = some d := by
  unfold pointExpr
  rw [point, integer_round, integer_round]
  simp [guard]

private def row : Expr → Option Occurrence
  | .app (.app (.app (.app (.app (.app (.const n []) i) a) b) j) w) f => do
    guard (n = ``Occurrence.mk)
    return ⟨← number i, ← number a, ← number b, ← point j,
      ← number w, ← point f⟩
  | _ => none

private def rowExpr (d : Occurrence) : Expr :=
  .app (.app (.app (.app (.app (.app (.const ``Occurrence.mk [])
    (mkRawNatLit d.tag)) (mkRawNatLit d.start))
    (mkRawNatLit d.finish)) (pointExpr d.jump))
    (mkRawNatLit d.weight)) (pointExpr d.dual)

private theorem row_round (d : Occurrence) : row (rowExpr d) = some d := by
  unfold rowExpr
  rw [row, point_round, point_round]
  simp [guard, number]

private def arc : Expr → Option Cut
  | .app (.app (.app (.app (.app (.const n []) u) k) a) b) p => do
    guard (n = ``Cut.mk)
    return ⟨← number u, ← number k, ← number a, ← number b,
      ← number p⟩
  | _ => none

private def arcExpr (d : Cut) : Expr :=
  .app (.app (.app (.app (.app (.const ``Cut.mk [])
    (mkRawNatLit d.source)) (mkRawNatLit d.slot))
    (mkRawNatLit d.left)) (mkRawNatLit d.right))
    (mkRawNatLit d.price)

private theorem arc_round (d : Cut) : arc (arcExpr d) = some d := by
  unfold arcExpr
  rw [arc]
  simp [guard, number]

private def axis : Expr → Option Axis
  | .app (.app (.app (.const n []) g) a) m => do
    guard (n = ``Axis.mk)
    return ⟨← rows g, ← vector ``Cut arc a, ← number m⟩
  | _ => none

private def axisExpr (d : Axis) : Expr :=
  .app (.app (.app (.const ``Axis.mk [])
    (Terms.masks d.groups)) (Terms.list ``Cut (d.arcs.map arcExpr)))
    (mkRawNatLit d.mask)

private theorem axis_round (d : Axis) : axis (axisExpr d) = some d := by
  unfold axisExpr
  rw [axis, mask, series _ _ _ arc_round]
  simp [guard, number]

private def request : Expr → Option Entalith.Address.Request
  | .app (.app (.app (.app (.app (.app (.app (.app (.app (.app (.app (.const n []) rev) build) run) u) k) p) es) x) y) m) cells => do
    guard (n = ``Entalith.Address.Request.mk)
    return ⟨← number rev, ← number build, ← number run, ← number u,
      ← number k, ← vector ``Point point p, ← vector ``Occurrence row es, ← axis x,
      ← axis y, ← number m, ← rows cells⟩
  | _ => none

private def requestExpr (d : Entalith.Address.Request) : Expr :=
  .app (.app (.app (.app (.app (.app (.app (.app (.app (.app (.app (.const ``Entalith.Address.Request.mk [])
    (mkRawNatLit d.revision)) (mkRawNatLit d.build))
    (mkRawNatLit d.run)) (mkRawNatLit d.anchor))
    (mkRawNatLit d.excess)) (Terms.list ``Point (d.positions.map pointExpr)))
    (Terms.list ``Occurrence (d.rows.map rowExpr))) (axisExpr d.x))
    (axisExpr d.y)) (mkRawNatLit d.both))
    (Terms.masks d.erasures)

private theorem request_round (d : Entalith.Address.Request) : request (requestExpr d) = some d := by
  unfold requestExpr
  rw [request, series _ _ _ point_round, series _ _ _ row_round, axis_round, axis_round, mask]
  simp [guard, number]

private def query : Expr → Option Query
  | .app (.app (.const k []) i) (.const b []) => do
    guard (k = ``Query.mk)
    return ⟨← number i, ← tag ``Bool.true ``Bool.false true false b⟩
  | _ => none

def provider : Expr → Option Entalith.Address.Request
  | .app (.const k []) r => do
    guard (k = `Entalith.Address.Valid)
    request r
  | _ => none

def reader : Expr → Option Entalith.Address.Expectation
  | .app (.app (.const k []) r) q => do
    guard (k = `Entalith.Address.Contract)
    return ⟨← request r, ← query q⟩
  | _ => none

theorem provider_round (r : Entalith.Address.Request) : provider (Addr.premise r).type = some r := by
  change provider (.app (.const `Entalith.Address.Valid []) (requestExpr r)) = _
  rw [provider, request_round]
  simp [guard]

theorem reader_round (g : Entalith.Address.Expectation) : reader (Addr.goal g).type = some g := by
  let q := Expr.app (.app (.const ``Query.mk []) (mkRawNatLit g.query.vertex))
    (.const (if g.query.fixed then ``Bool.true else ``Bool.false) [])
  have eq : query q = some g.query := by
    unfold q
    generalize g.query = target
    obtain ⟨i, b⟩ := target
    have diff : ``Bool.false ≠ ``Bool.true :=
      distinct ``Bool ['f','a','l','s','e'] ['t','r','u','e'] (by decide)
    cases b
    · change query (.app (.app (.const ``Query.mk []) (mkRawNatLit i)) (.const ``Bool.false [])) = _
      rw [query, no_tag diff]
      simp [guard, number]
    · change query (.app (.app (.const ``Query.mk []) (mkRawNatLit i)) (.const ``Bool.true [])) = _
      rw [query, yes_tag]
      simp [guard, number]
  change reader (.app (.app (.const `Entalith.Address.Contract []) (requestExpr g.request)) q) = _
  rw [reader, request_round, eq]
  simp [guard]

theorem reader_injective {a b : Entalith.Address.Expectation} (h : (Addr.goal a).type = (Addr.goal b).type) :
    a = b := by
  have same := congrArg reader h
  rwa [reader_round, reader_round, Option.some.injEq] at same

theorem edge_iff (p : Addr.Graph) (g : Entalith.Address.Expectation) (a b : Nat) :
    [(Addr.certificate p a).conclusion.type] =
      (Addr.locate g b).premises.map (fun f => f.2.type) ↔ p.data = g.request := by
  change [(Addr.premise p.data).type] = [(Addr.premise g.request).type] ↔ _
  constructor
  · intro h
    have same := congrArg provider (List.cons.inj h).1
    rwa [provider_round, provider_round, Option.some.injEq] at same
  · intro h
    rw [h]

end AddressReadback
