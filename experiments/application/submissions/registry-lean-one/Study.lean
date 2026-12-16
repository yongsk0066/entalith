import library.binary.View

namespace Study
open Entalith.Observation

def archive : Branch :=
  ⟨⟨811, 8, 8, [128, 64, 32, 8, 4, 2, 1], 34,
    ⟨[32, 64, 128], 0⟩⟩, ⟨[1, 2, 4], 0⟩⟩

def bank : Witness :=
  ⟨811, 8, 0x42, [4, 2, 1]⟩

theorem result : Contract 811 3 2 [archive] :=
  agree 811 3 2 archive []
    (cons 811 3 2 archive []
      (certifiedView 811 3 2 archive bank (by decide +kernel))
      (nil 811 3 2))

end Study
