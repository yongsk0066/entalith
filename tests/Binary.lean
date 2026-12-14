import proofs.Affine

open Entalith Binary Affine

namespace Controls

example : Fixed := (factorCheck.rule fixed combination).rebuild combined
example : Split := (directionCheck.rule split movement).rebuild moved
example : Affine.Empty := (contradictionCheck.rule empty cancellation).rebuild cancelled

def swapped (n : Nat) : Index 3 := ⟨n, fun i => 2 - i.val⟩

example : factorCheck.check fixed {combination with index := swapped 17} = false := rfl
example : directionCheck.check split {movement with index := swapped 18} = false := rfl
example : contradictionCheck.check empty {cancellation with index := swapped 19} = false := rfl
example : factorCheck.check fixed {combination with index := split.index} = false := rfl
example : factorCheck.check fixed {combination with mix := fun _ => zero} = false := rfl
example : factorCheck.check {fixed with offset := zero} combination = false := rfl
example : checkFactor fixed (bits 1) combination = false := rfl
example : directionCheck.check split {movement with delta := zero} = false := rfl
example : directionCheck.check split {movement with delta := bits 1} = false := rfl
example : directionCheck.check split {movement with witness := bits 0} = false := rfl
example : contradictionCheck.check empty {cancellation with rows := bits 1} = false := rfl
example : contradictionCheck.check {empty with b := zero} cancellation = false := rfl

-- Both projection rows factor, the offset is correct, yet no feasible witness exists.
def vacuous : FactorData := ⟨empty.index, zero, fun i => if i.val = 0 then bits 1 else bits 2⟩
example : compose vacuous.mix empty.a = empty.f := by
  funext i j
  exact Finite.of_all (p := fun i => same (compose vacuous.mix empty.a i) (empty.f i))
    (by decide) i |> equal |> (fun eq => congrFun eq j)
example : plus (mul vacuous.mix empty.b) empty.offset = zero := equal (by decide)
example : checkFactor empty zero vacuous = false := rfl

-- A consistent joint rename passes the mathematics but changes the subject.
def renamed := {fixed with index := columns 20}
def other := {combination with index := columns 20}
example : checkFactor renamed zero other = true := rfl
example : factorCheck.check renamed other = false := rfl

def shifted : Index 3 := ⟨17, fun i => i.val + 1⟩
def relabeled : Subject := {fixed with
  index := shifted
  distinct := fun _ _ h => Fin.ext (Nat.add_right_cancel h)}
example : checkFactor relabeled zero {combination with index := shifted} = true := rfl
example : factorCheck.check relabeled {combination with index := shifted} = false := rfl

example (result : Fixed) (i j : Fin 3) (sameName : fixed.index.column i = j.val) :
    i = j := (result.1.2 i j).mp sameName

-- A subset of the relaxed assignments need not contain the second witness.
def physical (x : Vec 3) : Prop := x = bits 1
example : ∀ x, physical x → split.feasible x := by
  rintro _ rfl
  exact equal (by decide)
example : ¬ Projection.Conflict physical split.output := by
  rintro ⟨x, y, hx, hy, different⟩
  exact different (congrArg split.output (Eq.trans hx (Eq.symm hy)))

end Controls

namespace Exhaustive

def system (r s b f c : Nat) : System 2 2 1 where
  index := ⟨0, Fin.val⟩
  distinct _ _ eq := Fin.ext eq
  a i := if i.val = 0 then bits r else bits s
  b := bits b
  f _ := bits f
  offset := bits c

/-- A separate bit per candidate, in the same order as the Python oracle. -/
def accepted (s : System 2 2 1) : Nat := Id.run do
  let mut mask := 0
  for p in [:2] do
    for x in [:4] do
      for m in [:4] do
        if checkFactor s (bits p) ⟨s.index, bits x, fun _ => bits m⟩ then
          mask := mask + 2^(p*16 + x*4 + m)
  for x in [:4] do
    for h in [:4] do
      if checkDirection s ⟨s.index, bits x, bits h⟩ then
        mask := mask + 2^(32 + x*4 + h)
  for u in [:4] do
    if checkContradiction s ⟨s.index, bits u⟩ then
      mask := mask + 2^(48 + u)
  return mask

end Exhaustive

def main : IO Unit := do
  for r in [:4] do
    for s in [:4] do
      for b in [:4] do
        for f in [:4] do
          for c in [:2] do
            IO.println (Exhaustive.accepted (Exhaustive.system r s b f c))
