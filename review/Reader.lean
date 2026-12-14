import library.Projection

/- Reviewer-owned model and challenges. The idealized frame admits two
   different words. The coarse right-hand summary admits a third one. -/
namespace Reader

inductive Word where
  | left | right | twin | rival

structure World where
  exposure : Nat
  word : Word

def parse (w : World) : Nat :=
  match w.word with
  | .left | .right | .twin => 0x00
  | .rival => 0x11

def accepted (epoch : Nat) (w : World) : Prop :=
  w.exposure = epoch ∧ (w.word = .left ∨ w.word = .right)

def lower (epoch : Nat) (w : World) : Prop :=
  w.exposure = epoch ∧ w.word = .left

def pending (epoch : Nat) (w : World) : Prop :=
  w.exposure = epoch ∧ (w.word = .right ∨ w.word = .twin)

def outer (epoch : Nat) (w : World) : Prop :=
  w.exposure = epoch ∧ w.word ≠ .rival

def conflicting (w : World) : Prop :=
  w.exposure = 18 ∧ (w.word = .left ∨ w.word = .rival)

def Feasible : Prop := ∃ w, accepted 17 w

-- State both components independently of the library's rule conclusion.
def GlobalBytes : Prop :=
  (∃ w, accepted 17 w) ∧ (∀ w, accepted 17 w → parse w = 0x00)

def Ambiguous : Prop :=
  ∃ w v, conflicting w ∧ conflicting v ∧ parse w ≠ parse v

-- This coarser upper bound admits a spurious rival at the same exposure.
def sameFrame (w : World) : Prop := w.exposure = 17

def BoundsLimit : Prop :=
  (∀ w, lower 17 w → accepted 17 w) ∧
  (∀ w, accepted 17 w → sameFrame w) ∧
  GlobalBytes ∧
  ¬ (∀ s : World → Prop, (∀ w, lower 17 w → s w) → (∀ w, s w → sameFrame w) →
    (∃ w, s w) ∧ (∀ w, s w → parse w = 0x00))

end Reader
