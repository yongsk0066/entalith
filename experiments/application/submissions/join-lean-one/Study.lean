import library.binary.View

namespace Study
open Entalith.Observation

def hit : Branch :=
  ⟨⟨802, 3, 12,
    [0x111, 0x222, 0x444, 0x888, 0x880, 0x110, 0x220, 0x440], 0xe6,
    ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def cancel : Witness :=
  ⟨802, 3, 0xe91, [0x21, 0x42, 0x84, 0x18]⟩

theorem result : Contract 802 4 1 [hit] :=
  agree 802 4 1 hit []
    (cons 802 4 1 hit []
      (certifiedView 802 4 1 hit cancel (by decide +kernel))
      (nil 802 4 1))

end Study
