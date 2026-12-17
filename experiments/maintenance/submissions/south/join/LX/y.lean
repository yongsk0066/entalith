import library.binary.View

namespace Study
open Entalith.Observation

def archive : Branch :=
  ⟨⟨932, 92, 12, [3120, 2400, 960, 640, 1041, 2082, 324, 648], 3,
     ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def evidence : Witness := ⟨932, 92, 3730, [31, 46, 76, 136]⟩

theorem result : Contract 932 4 2 [archive] :=
  agree 932 4 2 archive []
    (cons 932 4 2 archive []
      (certifiedView 932 4 2 archive evidence (by decide +kernel))
      (nil 932 4 2))

end Study
