import library.binary.View

namespace Study
open Entalith.Observation

def hit : Branch :=
  ⟨⟨801, 3, 12,
    [0x111, 0x222, 0x444, 0x888, 0x110, 0x220, 0x440, 0x880], 0x76,
    ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def cancel : Witness :=
  ⟨801, 3, 0xe91, [0x11, 0x22, 0x44, 0x88]⟩

theorem result : Contract 801 4 1 [hit] :=
  agree 801 4 1 hit []
    (cons 801 4 1 hit []
      (certifiedView 801 4 1 hit cancel (by decide +kernel))
      (nil 801 4 1))

end Study
