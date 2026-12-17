import library.binary.View

namespace Study
open Entalith.Observation

def archive : Branch :=
  ⟨⟨942, 94, 8, [192, 128, 6, 12, 24, 48, 96], 122,
     ⟨[32, 64, 128], 0⟩⟩, ⟨[1, 2, 4], 0⟩⟩

def evidence : Witness := ⟨942, 94, 214, [67, 3, 2]⟩

theorem result : Contract 942 3 6 [archive] :=
  agree 942 3 6 archive []
    (cons 942 3 6 archive []
      (certifiedView 942 3 6 archive evidence (by decide +kernel))
      (nil 942 3 6))

end Study
