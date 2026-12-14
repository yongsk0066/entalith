import library.binary.View

namespace Study
open Entalith.Observation

def epoch := 42
def boardA : Source := ⟨epoch, 3, 4, [3, 12], 1, ⟨[15, 12], 2⟩⟩
def boardB : Source := ⟨epoch, 7, 3, [7], 0, ⟨[7], 0⟩⟩
def first : Branch := ⟨boardA, ⟨[3], 1⟩⟩
def second : Branch := ⟨boardB, ⟨[1], 1⟩⟩

theorem a : Raw boardA 3 := certified boardA 3 ⟨42, 3, 1, [3, 2]⟩ rfl
theorem left : Aligned epoch 1 1 first := observe _ _ _ _ _ _ a rfl
theorem b : Raw boardB 0 := certified boardB 0 ⟨42, 7, 6, [1]⟩ rfl
theorem right : Aligned epoch 1 1 second := observe _ _ _ _ _ _ b rfl
theorem result : Contract epoch 1 1 [first, second] :=
  agree _ _ _ _ _ (cons _ _ _ _ _ left (cons _ _ _ _ _ right (nil _ _ _)))

end Study
