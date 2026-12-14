import Loom.MonadAlgebras.WP.Basic
import proofs.Bounded

namespace BoundedLoom
open Bounded

abbrev Program := StateT Int (ExceptT Int Id) Int

def update (up : Bool) : Program := do
  let x ← get
  let y := if up then x + 1 else x - 1
  if y < 0 ∨ 3 < y then throw y
  else
    set y
    return y

noncomputable def pre (bad : Int → Prop) (post : Int → Int → Prop)
    (program : Program) (state : Int) : Prop :=
  letI : IsHandler bad := {}
  wp program post state

def observe (bad : Int → Prop) (post : Int → Int → Prop) : Result → Prop
  | .ok (v, s) => post v s
  | .error e => bad e

theorem adequate (bad : Int → Prop) (post : Int → Int → Prop) (program : Program) (s : Int) :
    pre bad post program s ↔ observe bad post ((program s).run) := by
  letI : IsHandler bad := {}
  unfold pre
  rw [StateT.wp_eq]
  simp only [wp_except_handler_eq]
  have id_wp (v : Id Result) (q : Result → Prop) : wp (m := Id) v q = q v :=
    wp_pure (m := Id) v q
  rw [id_wp]
  unfold ExceptT.run
  generalize program s = value
  change Result at value
  cases value <;> simp [LE.pure, observe]

theorem operational (x : Fin 4) (up : Bool) :
    ((update up) x.val).run = Bounded.run x up := by
  let y := proposed x up
  change ((if y < 0 ∨ 3 < y then (throw y : Program) else do set y; return y) (x.val : Int)).run = _
  change _ = (if y < 0 ∨ 3 < y then Except.error y else Except.ok (y, y) : Result)
  split <;> rfl

theorem localRule (allow : Bool) (x : Fin 4) (up : Bool) :
    pre (failure allow x up) (success x up) (update up) x.val ↔
      accepts allow x up (Bounded.run x up) := by
  rw [adequate, operational]
  cases Bounded.run x up <;> rfl

def allInputs (allow : Bool) : Prop :=
  ∀ (x : Fin 4) (up : Bool), pre (failure allow x up) (success x up) (update up) x.val

theorem correspondence (allow : Bool) : allInputs allow ↔ Contract allow :=
  ⟨fun h x up => (localRule allow x up).mp (h x up),
   fun h x up => (localRule allow x up).mpr (h x up)⟩

theorem valid : allInputs true := (correspondence true).mpr direct
theorem invalid : ¬ allInputs false := fun h => boundaryErrors ((correspondence false).mp h)

#print axioms operational
#print axioms adequate
#print axioms localRule
#print axioms valid
#print axioms invalid

end BoundedLoom
