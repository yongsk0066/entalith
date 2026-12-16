import library.binary.View

namespace Entalith.Observation.Probe
open Binary

def sample (b : Branch) (n : Nat) : Sample := ⟨b, bits b.source.inputs n⟩

def display (width : Nat) (x : Sample) : Vec width := fun i => read x i.val

def fits (epoch : Nat) (x : Sample) : Bool :=
  let s := x.branch.source.system
  x.branch.source.epoch == epoch && same (mul s.a x.input) s.b

theorem valid {epoch : Nat} {x : Sample} (ok : fits epoch x = true) :
    permitted epoch [x.branch] x := by
  have ⟨stamp, feasible⟩ := Bool.and_eq_true_iff.mp ok
  exact ⟨List.mem_cons_self, Nat.eq_of_beq_eq_true stamp, Binary.equal feasible⟩

/-- The proposition forgets the proposed digits. The checker verifies
    the named occurrence, actual assignment and claimed reading. -/
structure Point where
  branch : Nat
  input : Nat
  value : Nat

def check (epoch width : Nat) (branches : List Branch) (p : Point) : Bool :=
  match branches.find? (fun b => b.source.branch == p.branch) with
  | none => false
  | some b =>
    let x := sample b p.input
    fits epoch x && same (display width x) (bits _ p.value)

theorem sound {epoch width : Nat} {branches : List Branch} {p : Point}
    (ok : check epoch width branches p = true) :
    ∃ x, permitted epoch branches x ∧ display width x = bits _ p.value := by
  unfold check at ok
  split at ok
  · contradiction
  · rename_i b found
    have ⟨sat, value⟩ := Bool.and_eq_true_iff.mp ok
    exact ⟨sample b p.input, ⟨List.mem_of_find?_eq_some found, (valid sat).2⟩, equal value⟩

end Entalith.Observation.Probe
