import library.binary.View

namespace Study
open Entalith.Observation

def literal : Branch :=
  ⟨⟨920, 93, 8, [192, 128, 3, 12, 24, 48, 96], 115,
     ⟨[32, 64, 128], 0⟩⟩, ⟨[1, 2, 4], 0⟩⟩

def evidence : Witness := ⟨920, 93, 172, [67, 3, 2]⟩

theorem result : Contract 920 3 5 [literal] :=
  agree 920 3 5 literal []
    (cons 920 3 5 literal []
      (certifiedView 920 3 5 literal evidence (by decide +kernel))
      (nil 920 3 5))

end Study
