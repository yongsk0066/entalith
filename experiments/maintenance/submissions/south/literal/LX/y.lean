import library.binary.View

namespace Study
open Entalith.Observation

def literal : Branch :=
  ⟨⟨942, 94, 8, [192, 128, 6, 12, 24, 48, 96], 122, ⟨[32, 64, 128], 0⟩⟩,
    ⟨[1, 2, 4], 0⟩⟩

def evidence : Witness := ⟨942, 94, 214, [67, 3, 2]⟩

theorem result : Contract 942 3 6 [literal] :=
  agree 942 3 6 literal []
    (cons 942 3 6 literal []
      (certifiedView 942 3 6 literal evidence (by decide +kernel))
      (nil 942 3 6))

end Study
