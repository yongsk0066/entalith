-- A rule exposes the remaining work and a checked way back to a fixed goal.
namespace RefinementStudy

structure Rule (goal : Prop) where
  needs : Prop
  rebuild : needs → goal

variable {G H : Prop}

def Rule.thenUse (r : Rule G) (s : Rule r.needs) : Rule G :=
  ⟨s.needs, fun hs => r.rebuild (s.rebuild hs)⟩

def Rule.both (r : Rule G) (s : Rule H) : Rule (G ∧ H) :=
  ⟨r.needs ∧ s.needs, fun h => ⟨r.rebuild h.1, s.rebuild h.2⟩⟩

theorem replay (r : Rule G) (s : Rule r.needs) (done : s.needs) : G :=
  (r.thenUse s).rebuild done

variable {X Y : Type} (W L U A B : X → Prop) (out : X → Y) (p : Y)

def Possible := ∃ x, W x
def Agrees := ∀ x, W x → out x = p
def UniqueAnswer := Possible W ∧ Agrees W out p

-- A lower witness moves toward W. Upper bounds flow in the opposite direction.
def lower (realize : ∀ x, L x → W x) : Rule (Possible W) :=
  ⟨Possible L, fun ⟨x, h⟩ => ⟨x, realize x h⟩⟩

def upper (cover : ∀ x, W x → U x) : Rule (Agrees W out p) :=
  ⟨Agrees U out p, fun h x hx => h x (cover x hx)⟩

def split (cover : ∀ x, U x → A x ∨ B x) : Rule (Agrees U out p) :=
  ⟨Agrees A out p ∧ Agrees B out p, fun h x hx =>
    (cover x hx).elim (h.1 x) (h.2 x)⟩

theorem fromBranches (realize : ∀ x, L x → W x) (outer : ∀ x, W x → U x)
    (cover : ∀ x, U x → A x ∨ B x) (w : Possible L)
    (a : Agrees A out p) (b : Agrees B out p) : UniqueAnswer W out p :=
  ((lower W L realize).both ((upper W U out p outer).thenUse
    (split U A B out p cover))).rebuild ⟨w, a, b⟩

-- A direct proof needs no search partition. Equality must be decidable here.
theorem exclude [DecidableEq Y] (w : Possible W)
    (noOther : ¬ ∃ x, W x ∧ out x ≠ p) : UniqueAnswer W out p := by
  refine ⟨w, fun x hx => ?_⟩
  by_cases h : out x = p
  · exact h
  · exact False.elim (noOther ⟨x, hx, h⟩)

-- Two worlds, only the first was inspected. Its answer does not close the goal.
theorem missingBranch :
    Possible (fun _ : Bool => True) ∧
    Agrees (fun x => x = false) id false ∧
    ¬ UniqueAnswer (fun _ => True) id false :=
  ⟨⟨false, trivial⟩, fun _ h => h, fun h => Bool.noConfusion (h.2 true trivial)⟩

theorem vacuous :
    Agrees (fun _ => False) id false ∧ ¬ UniqueAnswer (fun _ => False) id false :=
  ⟨fun _ h => h.elim, fun ⟨⟨_, h⟩, _⟩ => h⟩

#print axioms replay
#print axioms fromBranches
#print axioms exclude
#print axioms missingBranch
#print axioms vacuous
end RefinementStudy
