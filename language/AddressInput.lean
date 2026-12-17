import language.AddressGoal
import language.Syntax

/- The project linker and standalone editor share this bounded, data-only
   reader. A local preview has no environment or independent question. -/
namespace Entalith.Language.Addr
open Address

structure Graph where
  name : String
  data : Address.Request
  x : Address.Proof
  y : Address.Proof
  xLine : Nat
  yLine : Nat
  bothLine : Nat

structure Focus where
  name : String
  run : Nat
  anchor : Nat
  excess : Nat
  query : Address.Query

private def signed (r : Row) (i : Nat) (s : String) : Checked Int := do
  if s.startsWith "n" then
    let n ← natural (r.pos i) (s.drop 1).toString 65535
    if n == 0 then invalid (r.pos i) "use 0 for zero"
    return -Int.ofNat n
  return Int.ofNat (← natural (r.pos i) s 65535)

private def unsigned (r : Row) (i : Nat) (s : String) (high : Nat) :=
  natural (r.pos i) s high

private def bits (r : Row) (i : Nat) (s : String) : Checked Nat :=
  (GoalJSON.mask s 25).mapError fun _ => ⟨.invalid, r.pos i, "expected 25 bits in vertex order"⟩

private def line (b : Block) (i : Nat) (key : String) : Checked Row := do
  let some r := b.body[i]? | invalid b.header.span s!"missing {key}"
  unless r.words.head? == some key && r.words.getLast? == some ";" do
    invalid r.span s!"expected {key} record ending in ';'"
  return r

private def rest (r : Row) := (r.words.drop 1).dropLast.zipIdx 1

private def unsignedList (r : Row) (high : Nat) :=
  (rest r).mapM fun (s, i) => unsigned r i s high

private def point (r : Row) (i : Nat) : Checked Point := do
  let [_, j, x, y, _] := r.words | invalid r.span "expected point index x y;"
  unless j == toString i do invalid (r.pos 1) s!"expected vertex {i}"
  return ⟨← signed r 2 x, ← signed r 3 y⟩

private def occurrence (r : Row) : Checked Occurrence := do
  let [_, i, u, v, x, y, w, f, g, _] := r.words |
    invalid r.span "expected row tag source destination dx dy weight flowX flowY;"
  return ⟨← unsigned r 1 i 26, ← unsigned r 2 u 24, ← unsigned r 3 v 24,
    ⟨← signed r 4 x, ← signed r 5 y⟩, ← unsigned r 6 w 65535,
    ⟨← signed r 7 f, ← signed r 8 g⟩⟩

private def arc (r : Row) : Checked Cut := do
  let [_, u, k, a, b, p, _] := r.words |
    invalid r.span "expected arc source slot fromGroup toGroup price;"
  return ⟨← unsigned r 1 u 24, ← unsigned r 2 k 53, ← unsigned r 3 a 2,
    ← unsigned r 4 b 2, ← unsigned r 5 p 64⟩

private def axis (b : Block) (start : Nat) (which : String) :
    Checked (Axis × Address.Proof × Nat × Nat) := do
  let r ← line b start "axis"
  let [_, key, "mask", mask, _] := r.words | invalid r.span s!"expected axis {which} mask bits;"
  unless key == which do invalid (r.pos 1) s!"expected axis {which}"
  let groups ← line b (start+1) "groups"
  let gs ← unsignedList groups 2
  unless gs.length == 25 do invalid groups.span "expected 25 group numbers"
  let mut i := start+2
  let mut cuts := #[]
  for row in b.body.extract i b.body.size do
    if row.words.head? != some "arc" then break
    if cuts.size ≥ 54 then invalid row.span "more than 54 arcs"
    cuts := cuts.push (← arc (← line b i "arc"))
    i := i + 1
  let reps ← line b i "reps"
  let vs ← unsignedList reps 24
  unless vs.length == 3 do invalid reps.span "expected one representative for each of three groups"
  let other ← line b (i+1) "alternative"
  let alt ← (rest other).mapM fun (s, j) => signed other j s
  unless alt.isEmpty || alt.length == 25 do invalid other.span "expected no alternative or 25 coordinates"
  return (⟨gs, cuts.toList, ← bits r 3 mask⟩, ⟨vs, alt⟩, r.span.line, i+2)

def graph (c : Row) (b : Block) : Checked Graph := do
  let [_, _, _, "run", kind, "anchor", root, "excess", bound, ";"] := c.words |
    invalid c.span "expected run id anchor vertex excess cost;"
  let ["graph", name, "revision", rev, "build", image, "{"] := b.header.words |
    invalid b.header.span "expected graph name revision hex build hex {"
  let pin ← (digest rev 40).mapError fun e => ⟨.invalid, b.header.pos 3, e⟩
  let build ← (digest image 64).mapError fun e => ⟨.invalid, b.header.pos 5, e⟩
  let ps ← (List.range 25).mapM fun i => do point (← line b i "point") i
  let rows ← (List.range 27).mapM fun i => do occurrence (← line b (25+i) "row")
  let (x, wx, lx, i) ← axis b 52 "x"
  let (y, wy, ly, j) ← axis b i "y"
  let both ← line b j "both"
  let [_, pair, _] := both.words | invalid both.span "expected both bits;"
  let cells ← line b (j+1) "erasures"
  if let some extra := b.body[j+2]? then invalid extra.span "unexpected record after erasures"
  let es ← unsignedList cells 840
  if es.length > 100 then invalid cells.span "more than 100 erasures"
  let input : Address.Request := ⟨pin, build, ← unsigned c 4 kind 2, ← unsigned c 6 root 24,
    ← unsigned c 8 bound 63, ps, rows, x, y, ← bits both 1 pair, es⟩
  return ⟨name, input, wx, wy, lx, ly, both.span.line⟩

def focus (c : Row) (b : Block) : Checked Focus := do
  let [_, _, _, mode, "run", kind, "anchor", root, "excess", bound, ";"] := c.words |
    invalid c.span "expected fixed or movable followed by run id anchor vertex excess cost;"
  unless mode == "fixed" || mode == "movable" do invalid (c.pos 3) "expected fixed or movable"
  let ["focus", name, "{"] := b.header.words | invalid b.header.span "expected focus name {"
  let [r] := b.body.toList | invalid b.header.span "expected one selected vertex"
  let ["vertex", v, ";"] := r.words | invalid r.span "expected vertex index;"
  return ⟨name, ← unsigned c 5 kind 2, ← unsigned c 7 root 24, ← unsigned c 9 bound 63,
    ⟨← unsigned r 1 v 24, mode == "fixed"⟩⟩

end Entalith.Language.Addr
