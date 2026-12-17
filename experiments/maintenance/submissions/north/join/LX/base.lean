import library.binary.View

namespace Study
open Entalith.Observation

def chart : Branch :=
  ⟨⟨910, 91, 12, [2065, 290, 580, 1160, 2064, 288, 576, 1152], 69,
    ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def evidence : Witness := ⟨910, 91, 3729, [17, 34, 68, 136]⟩

theorem result : Contract 910 4 1 [chart] :=
  agree 910 4 1 chart []
    (cons 910 4 1 chart []
      (certifiedView 910 4 1 chart evidence (by decide +kernel))
      (nil 910 4 1))

end Study
