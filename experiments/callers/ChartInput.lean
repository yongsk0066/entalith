import experiments.callers.Chart
import audit.Kernel

/- Decode a numeric caller capture into data and ground terms. -/
namespace ChartInput
open Lean Entalith.Audit

def expect (ok : Bool) (what : String) : IO Unit :=
  unless ok do throw (IO.userError what)

def encode (width : Nat) (xs : List Nat) : IO Nat := do
  expect (xs.all (· < 1 <<< width)) "field exceeds width"
  return xs.reverse.foldl (fun n x => (n <<< width) + x) 1

def bytes (xs : List Nat) := encode 8 xs.reverse

def literal (name : Name) (fields : Array Nat) : Expr :=
  mkAppN (mkConst name) (fields.map mkRawNatLit)

def refl (b : Bool) :=
  mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) (mkConst (if b then ``Bool.true else ``Bool.false))

def computes (k : Kernel.Environment) (expected : Bool) (term : Expr) : IO Unit := do
  let value := mkConst (if expected then ``Bool.true else ``Bool.false)
  let goal := mkApp3 (mkConst ``Eq [.succ .zero]) (mkConst ``Bool) term value
  checkTerm k goal (refl expected)

def viewExpr (v : Chart.View) := literal ``Chart.View.mk #[v.xy, v.grid]

def inputExpr (s : Chart.Input) :=
  mkAppN (literal ``Chart.Input.mk #[s.revision, s.build, s.raster, s.config, s.facets])
    (#[s.base, s.zero, s.east, s.west, s.south, s.north].map viewExpr)

def hitExpr (h : Chart.Hit) :=
  mkApp3 (literal ``Chart.Hit.mk #[h.build, h.report, h.choices, h.shifts])
    (viewExpr h.final) (mkRawNatLit h.words) (mkRawNatLit h.payload)

def evidenceExpr (w : Chart.Evidence) :=
  literal ``Chart.Evidence.mk #[w.picked, w.words, w.payload, w.measured, w.decoded, w.bytes, w.plane, w.stream]

def chart (data : List (List Nat)) : IO (Chart.Input × Chart.Hit × Chart.Evidence) := do
  let [pin, build, raster, config, facets, base, bg, zero, zg, east, eg, west, wg, south, sg, north, ng,
       status, choices, shifts, xy, grid, words, raw, picked, pw, pp, measured, decoded, again] := data |
    throw (IO.userError "chart fields")
  let view := fun (a b : List Nat) => do
    return (⟨← encode 8 a, ← encode 32 b⟩ : Chart.View)
  let s : Chart.Input := ⟨← bytes pin, ← bytes build, ← encode 8 raster, ← encode 16 config,
    ← encode 8 facets, ← view base bg, ← view zero zg, ← view east eg, ← view west wg,
    ← view south sg, ← view north ng⟩
  let h : Chart.Hit := ⟨← bytes build, ← encode 16 status, ← encode 16 choices, ← encode 16 shifts,
    ← view xy grid, ← bytes words, ← bytes raw⟩
  let plane ← encode 1 (grid.map (· >>> 31))
  let w : Chart.Evidence := ⟨← encode 32 picked, ← bytes pw, ← bytes pp, ← encode 32 measured,
    ← bytes decoded, ← bytes again, plane, Words.scan 29 plane >>> 7⟩
  return (s, h, w)

def joined (s : Chart.Input) (h : Chart.Hit) :=
  mkApp2 (mkConst ``Chart.Joined) (inputExpr s) (hitExpr h)

def certified (s : Chart.Input) (h : Chart.Hit) (w : Chart.Evidence) :=
  mkApp4 (mkConst ``Chart.certified) (inputExpr s) (hitExpr h) (evidenceExpr w) (refl true)

end ChartInput
