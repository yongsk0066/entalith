import library.binary.View

namespace Study
open Entalith.Observation

def chart : Branch :=
  ⟨⟨932, 92, 12, [3120, 2400, 960, 640, 1041, 2082, 324, 648], 3,
    ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def selected : Witness := ⟨932, 92, 3730, [31, 46, 76, 136]⟩

theorem result : Contract 932 4 2 [chart] :=
  agree 932 4 2 chart []
    (cons 932 4 2 chart []
      (certifiedView 932 4 2 chart selected (by decide +kernel))
      (nil 932 4 2))

end Study
