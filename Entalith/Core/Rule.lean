namespace Entalith.Core

/-- One sufficient route to a goal. The residual work is itself a proposition. -/
structure Rule (goal : Prop) where
  needs : Prop
  rebuild : needs → goal

variable {G H : Prop}

def Rule.close (proof : G) : Rule G := ⟨True, fun _ => proof⟩

def Rule.thenUse (r : Rule G) (s : Rule r.needs) : Rule G :=
  ⟨s.needs, fun h => r.rebuild (s.rebuild h)⟩

def Rule.both (r : Rule G) (s : Rule H) : Rule (G ∧ H) :=
  ⟨r.needs ∧ s.needs, fun h => ⟨r.rebuild h.1, s.rebuild h.2⟩⟩

/-- The premise of a quantified goal must hold for every index. -/
def Rule.forallOf {I : Type _} {g : I → Prop} (r : ∀ i, Rule (g i)) :
    Rule (∀ i, g i) :=
  ⟨∀ i, (r i).needs, fun h i => (r i).rebuild (h i)⟩

theorem Rule.replay (r : Rule G) (s : Rule r.needs) (done : s.needs) : G :=
  (r.thenUse s).rebuild done

/-- A Boolean result is usable only through a checker-specific soundness proof.
    The same input and witness occur in the residual equality. -/
structure Checker (X : Type _) (W : Type _) (spec : X → Prop) where
  check : X → W → Bool
  sound : ∀ x w, check x w = true → spec x

def Checker.rule {X W : Type _} {spec : X → Prop}
    (c : Checker X W spec) (x : X) (w : W) : Rule (spec x) :=
  ⟨c.check x w = true, c.sound x w⟩

end Entalith.Core
