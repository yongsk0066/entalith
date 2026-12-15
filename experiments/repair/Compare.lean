import experiments.repair.Repair

open Entalith.Repair

#print axioms Entalith.Repair.preserves
#print axioms Entalith.Repair.stale
#print axioms Entalith.Repair.retired
#print axioms Entalith.Repair.original

private def words := ["", "#", "a", "b", "a#a", "#ab", "aab", "aa#ab#ba"]

private def bytes (s : String) := s.toList.map Char.toNat

private def edits : List Edit :=
  (List.range 4).flatMap fun n =>
    [("", "a"), ("a", ""), ("a", "b"), ("b", "aa"), ("ab", "b"), ("aa", "")].map fun (x, y) =>
      ⟨n, bytes x, bytes y⟩

private def test (s : String) (steps : List Edit) : String := Id.run do
  let xs := s.toList.map fun c =>
    if c == '#' then Byte.fixed c.toNat else Byte.evidence c.toNat
  let some ys := patch steps xs | return "-"
  let text := String.ofList (ys.map fun
    | .fixed n | .evidence n => Char.ofNat n)
  return if text == s then "-" else "+" ++ text

def main : IO Unit := do
  for s in words do
    for e in edits do
      IO.println (test s [e])
      for f in edits do
        -- The Python surface excludes coincident starting positions.
        unless e.before.isEmpty && f.gap == 0 do
          IO.println (test s [e, f])
