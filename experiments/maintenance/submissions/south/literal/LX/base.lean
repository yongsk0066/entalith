import library.binary.View

namespace Study
open Entalith.Observation

def literal : Branch :=
  ⟨⟨940, 94, 8, [128, 3, 12, 24, 48, 96, 192], 63, ⟨[32, 64, 128], 0⟩⟩,
    ⟨[1, 2, 4], 0⟩⟩

def evidence : Witness := ⟨940, 94, 214, [97, 65, 1]⟩

theorem result : Contract 940 3 6 [literal] :=
  agree 940 3 6 literal []
    (cons 940 3 6 literal []
      (certifiedView 940 3 6 literal evidence (by decide +kernel))
      (nil 940 3 6))

end Study
