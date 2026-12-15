import language.Affine

/- A proposal for an affine projection proof. No solver result is a premise.
   The term is always an application of Observation.certified, including when
   the row combinations came from a previous review. -/
namespace Entalith.Language.Infer
open Lean Observation

structure Recipe where
  subject : Observation.Source
  value : Nat
  input : Nat
  mix : List Nat
  deriving BEq, FromJson, ToJson

def Recipe.witness (r : Recipe) : Witness :=
  ⟨r.subject.epoch, r.subject.branch, r.input, r.mix⟩

def Recipe.evidence (r : Recipe) : Evidence := .projection r.value r.witness

private structure Pivot where
  column : Nat
  row : Nat
  mask : Nat
  rhs : Bool

private structure Basis where
  pivots : Array Pivot := #[]
  columns : Nat := 0
  equations : Nat := 0

private def parity (x : Nat) : Bool := Id.run do
  let mut bit := false
  for i in [:32] do bit := bit ^^ x.testBit i
  return bit

private def reduce (basis : Basis) (row mask : Nat) : Nat × Nat := Id.run do
  let mut v := row
  let mut mix := mask
  for p in basis.pivots do
    if v.testBit p.column then
      v := v ^^^ p.row
      mix := mix ^^^ p.mask
  return (v, mix)

/-- Insert equations in input order. Each new pivot has zeros in all earlier
    pivot columns. Its mask uses only the selected original equations. -/
private def echelon (s : Observation.Source) : Except String Basis := do
  let mut basis : Basis := {}
  for (row, i) in s.equations.zipIdx do
    let (v, mix) := reduce basis row (1 <<< i)
    let rhs := parity (mix &&& s.rhs)
    if v != 0 then
      let p := v.log2
      basis := ⟨basis.pivots.push ⟨p, v, mix, rhs⟩,
                basis.columns ||| (1 <<< p), basis.equations ||| (1 <<< i)⟩
    else if rhs then
      throw s!"equation {i} contradicts earlier equations, supply a contradiction proof"
  return basis

private def applyRows (rows : List Nat) (input : Nat) : Nat := Id.run do
  let mut v := 0
  for (row, i) in rows.zipIdx do
    if parity (input &&& row) then v := v ||| (1 <<< i)
  return v

private def combine (rows : List Nat) (mask : Nat) : Nat := Id.run do
  let mut v := 0
  for (row, i) in rows.zipIdx do
    if mask.testBit i then v := v ^^^ row
  return v

/-- The witness must have all free bits zero. Mixes must use only the
    independent equation rows. Both restrictions matter even when another
    certificate could prove the very same judgment. Check the full recipe,
    including unused high bits, before bypassing construction. -/
private def matchesBasis (s : Observation.Source) (basis : Basis) (r : Recipe) : Bool := Id.run do
  if r.subject != s || r.input &&& basis.columns != r.input ||
      r.mix.length != s.project.rows.length then return false
  for (mask, row) in r.mix.zip s.project.rows do
    if mask &&& basis.equations != mask || combine s.equations mask != row then return false
  return applyRows s.equations r.input == s.rhs &&
    (applyRows r.mix s.rhs ^^^ s.project.offset) == r.value

/-- A miss is not a refusal. Derive the canonical recipe from the current
    system. Failure here leaves the proof open. Only replay can certify it. -/
def propose (s : Observation.Source) (prior : Option Recipe) :
    Except String (Recipe × Bool) := do
  let basis ← echelon s
  if let some r := prior then
    if matchesBasis s basis r then return (r, true)
  let mut input := 0
  for p in basis.pivots.reverse do
    if parity (input &&& p.row) != p.rhs then input := input ||| (1 <<< p.column)
  let mut rows := #[]
  for (row, i) in s.project.rows.zipIdx do
    let (v, mask) := reduce basis row 0
    if v != 0 then throw s!"projection row {i} is not determined by the equations"
    rows := rows.push mask
  let value := applyRows rows.toList s.rhs ^^^ s.project.offset
  return (⟨s, value, input, rows.toList⟩, false)

end Entalith.Language.Infer
