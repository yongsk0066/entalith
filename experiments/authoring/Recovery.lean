import library.binary.View

namespace Study
open Entalith.Observation

def epoch := 17
def west : Source := ⟨epoch, 17, 3, [3, 6], 1, ⟨[5, 6], 1⟩⟩
def east : Source := ⟨epoch, 18, 2, [1, 2], 3, ⟨[1, 2], 0⟩⟩
def first : Branch := ⟨west, ⟨[1, 2], 0⟩⟩
def second : Branch := ⟨east, ⟨[1, 2], 3⟩⟩

theorem a : Raw west 0 := certified west 0 ⟨17, 17, 1, [3, 2]⟩ rfl
theorem left : Aligned epoch 2 0 first := observe _ _ _ _ _ _ a rfl
theorem b : Raw east 3 := certified east 3 ⟨17, 18, 3, [1, 2]⟩ rfl
theorem right : Aligned epoch 2 0 second := observe _ _ _ _ _ _ b rfl
theorem result : Contract epoch 2 0 [first, second] :=
  agree _ _ _ _ _ (cons _ _ _ _ _ left (cons _ _ _ _ _ right (nil _ _ _)))

end Study
