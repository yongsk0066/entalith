import library.binary.View

namespace Study
open Entalith.Observation

def chart : Branch :=
  ⟨⟨930, 92, 12, [529, 1058, 2116, 392, 528, 1056, 2112, 384], 236,
    ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def selected : Witness := ⟨930, 92, 3730, [17, 34, 68, 136]⟩

theorem result : Contract 930 4 2 [chart] :=
  agree 930 4 2 chart []
    (cons 930 4 2 chart []
      (certifiedView 930 4 2 chart selected (by decide +kernel))
      (nil 930 4 2))

end Study
