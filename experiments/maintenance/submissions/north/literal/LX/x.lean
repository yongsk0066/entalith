import library.binary.View

namespace Study
open Entalith.Observation

def literal : Branch :=
  ⟨⟨921, 93, 8, [128, 3, 6, 24, 48, 96, 192], 125,
     ⟨[32, 64, 128], 0⟩⟩, ⟨[1, 2, 4], 0⟩⟩

def evidence : Witness := ⟨921, 93, 172, [97, 65, 1]⟩

theorem result : Contract 921 3 5 [literal] :=
  agree 921 3 5 literal []
    (cons 921 3 5 literal []
      (certifiedView 921 3 5 literal evidence (by decide +kernel))
      (nil 921 3 5))

end Study
