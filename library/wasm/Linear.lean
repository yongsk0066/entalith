import library.wasm.Execution

/- A small symbolic interpreter for straight-line Wasm. It recovers two
   affine expressions under a final bitwise AND. The consumer chooses
   which coefficients and masks suffice for its own specification. -/
namespace Entalith.Wasm

structure Form where
  first : Nat
  second : Nat
  bias : Word

namespace Form

def eval (x y : Word) (t : Form) : Word :=
  ⟨(t.first * x.val + t.second * y.val + t.bias.val) % 2^32, Nat.mod_lt _ (by decide)⟩

def plus (u v : Form) : Form :=
  ⟨u.first + v.first, u.second + v.second, add u.bias v.bias⟩

theorem eval_plus (x y : Word) (u v : Form) :
    eval x y (plus u v) = add (eval x y u) (eval x y v) := by
  apply Fin.ext
  simp only [plus, eval, add, Nat.add_mul, Nat.add_mod_mod, Nat.mod_add_mod]
  congr 1
  omega

theorem constant (x y k : Word) : eval x y ⟨0,0,k⟩ = k := by
  apply Fin.ext
  simp [eval, Nat.mod_eq_of_lt k.isLt]

theorem left (x y : Word) : eval x y ⟨1,0,0⟩ = x := by
  apply Fin.ext
  simp [eval, Nat.mod_eq_of_lt x.isLt]

theorem right (x y : Word) : eval x y ⟨0,1,0⟩ = y := by
  apply Fin.ext
  simp [eval, Nat.mod_eq_of_lt y.isLt]

end Form

namespace Masked

def scan : List Op → List Form → Option (Form × Form)
  | [], _ => none
  | op :: ops, s =>
    match op with
    | .const k => scan ops (⟨0,0,k⟩ :: s)
    | .get .l0 => scan ops (⟨1,0,0⟩ :: s)
    | .get .l1 => scan ops (⟨0,1,0⟩ :: s)
    | .add =>
      match s with
      | v :: u :: rest => scan ops (u.plus v :: rest)
      | _ => none
    | .band =>
      match ops, s with
      | [], [v, u] => some (u,v)
      | _, _ => none
    | _ => none

def analyze : Code → Option (Form × Form)
  | ⟨[], [], ops⟩ => scan ops []
  | _ => none

private def frame (x y : Word) (s : List Form) : Frame :=
  ⟨x,y,0,s.map (Form.eval x y)⟩

private theorem steps {ops : List Op} {s : List Form} {u v : Form}
    (m : Memory) (x y : Word) (h : scan ops s = some (u,v)) :
    Steps false ops m (frame x y s) ops.length
      (.normal m ⟨x,y,0,[band (u.eval x y) (v.eval x y)]⟩) := by
  induction ops generalizing s with
  | nil => contradiction
  | cons op ops ih =>
    cases op <;> simp only [scan] at h <;> try contradiction
    · refine .next ?_ (ih h)
      simp [step, frame, Form.constant]
    · rename_i i
      cases i
      · refine .next ?_ (ih h)
        simp [step, frame, Frame.read, Form.left]
      · refine .next ?_ (ih h)
        simp [step, frame, Frame.read, Form.right]
      · contradiction
    · split at h <;> try contradiction
      cases h
      exact .next rfl (.nil _ _)
    · split at h <;> try contradiction
      refine .next ?_ (ih h)
      simp [step, frame, Form.eval_plus]

theorem sound {c : Code} {u v : Form} (h : analyze c = some (u,v))
    (m : Memory) (x y : Word) :
    Executes c m x y c.bound (.returned (band (u.eval x y) (v.eval x y)) m) := by
  unfold analyze at h
  split at h <;> try contradiction
  exact .returned (.nil _ _) (.nil _ _) (steps m x y h)

end Masked
end Entalith.Wasm
