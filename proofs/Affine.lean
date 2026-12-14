import review.Affine
import library.Certificate

namespace Affine
open Entalith Core Binary

abbrev FactorData := Factor 2 3 2
abbrev DirectionData := Direction 3
abbrev ContradictionData := Contradiction 2 3

def factorCheck : Checker Subject FactorData uniqueOutput := factor (columns 17) zero
def directionCheck : Checker Subject DirectionData twoOutputs := direction (columns 18)
def contradictionCheck : Checker Subject ContradictionData noInput := contradiction (columns 19)

def combination : FactorData :=
  ⟨⟨17, Fin.val⟩, bits 1, fun i => if i.val = 0 then bits 3 else bits 2⟩
def movement : DirectionData := ⟨⟨18, Fin.val⟩, bits 1, bits 7⟩
def cancellation : ContradictionData := ⟨⟨19, Fin.val⟩, bits 3⟩

def FactorOK : Prop := factorCheck.check fixed combination = true
def DirectionOK : Prop := directionCheck.check split movement = true
def ContradictionOK : Prop := contradictionCheck.check empty cancellation = true

theorem combined : FactorOK := rfl
theorem moved : DirectionOK := rfl
theorem cancelled : ContradictionOK := rfl

end Affine
