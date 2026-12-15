import experiments.callers.Audit
import experiments.callers.Clipped

/- Only numbers are imported from the instrumented caller. The kernel
   receives literal arguments and separately assembled conclusion types. -/
open Lean Entalith.Audit CallerAudit

private def expect (ok : Bool) (what : String) : IO Unit :=
  unless ok do throw (IO.userError what)

private def encode (width : Nat) (xs : List Nat) : IO Nat := do
  expect (xs.all (· < 1 <<< width)) "field exceeds width"
  return xs.reverse.foldl (fun n x => (n <<< width) + x) 1

private def bytes (xs : List Nat) := encode 8 xs.reverse

private def literal (name : Name) (fields : Array Nat) : Expr :=
  mkAppN (mkConst name) (fields.map mkRawNatLit)

private def refl (b : Bool) :=
  mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) (mkConst (if b then ``Bool.true else ``Bool.false))

private def computes (k : Kernel.Environment) (expected : Bool) (term : Expr) : IO Unit := do
  let value := mkConst (if expected then ``Bool.true else ``Bool.false)
  let goal := mkApp3 (mkConst ``Eq [.succ .zero]) (mkConst ``Bool) term value
  checkTerm k goal (refl expected)

/-- Flip a format bit, one remainder bit and the last parity bit. For
    parity change the grid AND the byte stream. The layout succeeds,
    leaving the check bytes as the reason for rejection. -/
private def wordControls (k : Kernel.Environment) (n plane stream words payload : Nat) : IO Nat := do
  let (accept, fmt) := if n == 29 then (``Words.accepts3, 0x5e7c) else (``Words.accepts5, 0x19d0)
  let parity := plane ^^^ (1 <<< ((n-12)*n+1))
  let changed := stream ^^^ 1
  computes k true (literal ``Words.layout #[n, parity, changed, fmt])
  let changes := #[(plane ^^^ (1 <<< (8*n)), stream), (plane ^^^ (1 <<< ((n-9)*n)), stream),
    (parity, changed)]
  for (p, s) in changes do computes k false (literal accept #[p, s, words, payload])
  return changes.size

private def viewExpr (v : Chart.View) := literal ``Chart.View.mk #[v.xy, v.grid]

private def inputExpr (s : Chart.Input) :=
  mkAppN (literal ``Chart.Input.mk #[s.revision, s.build, s.raster, s.config, s.facets])
    (#[s.base, s.zero, s.east, s.west, s.south, s.north].map viewExpr)

private def hitExpr (h : Chart.Hit) :=
  mkApp3 (literal ``Chart.Hit.mk #[h.build, h.report, h.choices, h.shifts])
    (viewExpr h.final) (mkRawNatLit h.words) (mkRawNatLit h.payload)

private def evidenceExpr (w : Chart.Evidence) :=
  literal ``Chart.Evidence.mk #[w.picked, w.words, w.payload, w.measured, w.decoded, w.bytes, w.plane, w.stream]

private def chart (data : List (List Nat)) : IO (Chart.Input × Chart.Hit × Chart.Evidence) := do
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

private def joined (s : Chart.Input) (h : Chart.Hit) :=
  mkApp2 (mkConst ``Chart.Joined) (inputExpr s) (hitExpr h)

private def checkChart (k : Kernel.Environment) (s : Chart.Input) (h : Chart.Hit)
    (w : Chart.Evidence) : IO (Kernel.Environment × Nat × Nat × Nat) := do
  let proof := mkApp4 (mkConst ``Chart.certified) (inputExpr s) (hitExpr h) (evidenceExpr w) (refl true)
  let stored ← prove k `Entalith.Checked.joined (joined s h) proof
  -- Two independent checks for each change. The old theorem has the wrong
  -- type. The original evidence also computes to false on that new input.
  let changes := #[
    ({s with raster := s.raster ^^^ 1}, h),
    ({s with facets := s.facets ^^^ 1}, h),
    ({s with east := {s.east with grid := s.east.grid ^^^ (1 <<< (32*9))}}, h),
    ({s with config := s.config ^^^ (1 <<< 64)}, h),
    ({s with build := s.build ^^^ 1}, h),
    (s, {h with report := h.report ^^^ (1 <<< 32)}),
    (s, {h with choices := h.choices ^^^ 1}),
    (s, {h with shifts := h.shifts ^^^ 1}),
    (s, {h with final := {h.final with xy := h.final.xy ^^^ 1}}),
    (s, {h with final := {h.final with grid := h.final.grid ^^^ 1}}),
    (s, {h with words := h.words ^^^ 1}),
    (s, {h with payload := h.payload ^^^ 1})]
  for (a, b) in changes do
    reject stored (joined a b) (mkConst `Entalith.Checked.joined)
    computes k false (mkApp3 (mkConst ``Chart.check) (inputExpr a) (hitExpr b) (evidenceExpr w))
  -- Make every copy of a bad value agree, including the re-decode.
  -- Acceptance must still depend on the independent bitstream.
  let words := h.words ^^^ 1
  let payload := h.payload ^^^ 1
  let grid := h.final.grid ^^^ 1
  let copies := #[
    ({h with words}, {w with words, decoded := words}),
    ({h with payload}, {w with payload, bytes := payload}),
    ({h with final := {h.final with grid}}, {w with picked := grid, measured := grid})]
  for (b, v) in copies do
    computes k true (mkApp2 (mkConst ``Chart.agrees) (hitExpr b) (evidenceExpr v))
    computes k false (mkApp3 (mkConst ``Chart.check) (inputExpr s) (hitExpr b) (evidenceExpr v))
  let syntaxChanges ← wordControls k 29 w.plane w.stream h.words h.payload
  return (stored, changes.size, copies.size, syntaxChanges)

private def spaceExpr (s : Clipped.Space) :=
  literal ``Clipped.Space.mk #[s.revision, s.build, s.base, s.left, s.right, s.options]

private def returnExpr (r : Clipped.Return) := literal ``Clipped.Return.mk #[r.report, r.choice, r.raw]

private def clipped (data : List (List Nat)) : IO (Clipped.Space × Clipped.Return) := do
  let [pin, build, base, left, right, options, report, choice, raw] := data |
    throw (IO.userError "cap fields")
  return (⟨← bytes pin, ← bytes build, ← encode 1 base, ← encode 1 left, ← encode 1 right, ← encode 1 options⟩,
          ⟨← encode 16 report, ← encode 16 choice, ← bytes raw⟩)

private def checkClipped (k : Kernel.Environment) (data : List (List Nat)) (s : Clipped.Space)
    (m : Clipped.Return) (t : Clipped.Space) (h : Clipped.Return) : IO (Nat × Nat × Nat) := do
  let [option, grid, words, raw] := data | throw (IO.userError "late hit fields")
  expect ((← encode 16 option) == h.choice && (← bytes raw) == h.raw) "inconsistent hit"
  let plane ← encode 1 grid
  let stream := Words.scan 37 plane >>> 7
  let w ← bytes words
  let claim := fun (a : Clipped.Space) (b : Clipped.Return) (c : Clipped.Space) (d : Clipped.Return) =>
    mkApp4 (mkConst ``Clipped.Witness) (spaceExpr a) (returnExpr b) (spaceExpr c) (returnExpr d)
  let proof := mkAppN (mkConst ``Clipped.counterexample)
    #[spaceExpr s, returnExpr m, returnExpr h, mkRawNatLit plane, mkRawNatLit stream, mkRawNatLit w, refl true]
  let checked ← prove k `Entalith.Checked.late (claim s m t h) proof
  let goals := #[claim s m {t with options := t.options ^^^ 1} h,
    claim s m {t with build := t.build ^^^ 1} h,
    claim s m {t with left := t.left ^^^ 1} h,
    claim s {m with report := m.report ^^^ 1} t h,
    claim s m t {h with choice := h.choice ^^^ 1}, claim s m t {h with raw := h.raw ^^^ 1}]
  for g in goals do reject checked g (mkConst `Entalith.Checked.late)
  let alterations := #[
    ({m with choice := h.choice}, h, plane, w),
    ({m with raw := h.raw}, h, plane, w),
    ({m with report := m.report ^^^ 1}, h, plane, w),
    (m, {h with report := h.report ^^^ 1}, plane, w),
    (m, {h with choice := h.choice ^^^ 1}, plane, w),
    (m, {h with raw := h.raw ^^^ 1}, plane, w),
    (m, h, plane ^^^ 1, w), (m, h, plane, w ^^^ 1)]
  for (a, b, p, v) in alterations do
    computes k false (mkAppN (mkConst ``Clipped.check) #[spaceExpr s, returnExpr a, returnExpr b,
      mkRawNatLit p, mkRawNatLit stream, mkRawNatLit v])
  return (goals.size, alterations.size, ← wordControls k 37 plane stream w h.raw)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected a numeric capture")
  let fields : List (List (List Nat)) ← IO.ofExcept (Json.parse (← IO.FS.readFile path) >>= fromJson?)
  let [first, second, missed, found, late] := fields | throw (IO.userError "expected five captures")
  initSearchPath (← findSysroot)
  let (k, report) ← kernel #[`experiments.callers.Clipped]
    #[`Words.divisors, `Words.formats, `Words.pointwise, `Chart.certified, `Clipped.counterexample]
  let (a, h, p) ← chart first
  let (b, u, q) ← chart second
  let (ka, ca, da, wa) ← checkChart k a h p
  let (kb, cb, db, wb) ← checkChart k b u q
  reject ka (joined b u) (mkConst `Entalith.Checked.joined)
  reject kb (joined a h) (mkConst `Entalith.Checked.joined)
  let (s, m) ← clipped missed
  let (t, r) ← clipped found
  let (negative, values, wc) ← checkClipped k late s m t r
  let counters := [("chartChanges", ca+cb), ("swaps", 2), ("capChanges", negative),
    ("capChecks", values), ("coordinated", da+db), ("wordChecks", wa+wb+wc)]
  IO.println (counters.foldl (fun j (name, n) => j.setObjVal! name (toJson n)) report).compress
