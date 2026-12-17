import library.binary.View

namespace Study
open Entalith.Observation

def archive : Branch :=
  ⟨⟨930, 92, 12, [529, 1058, 2116, 392, 528, 1056, 2112, 384], 236,
     ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def evidence : Witness := ⟨930, 92, 3730, [17, 34, 68, 136]⟩

theorem result : Contract 930 4 2 [archive] :=
  agree 930 4 2 archive []
    (cons 930 4 2 archive []
      (certifiedView 930 4 2 archive evidence (by decide +kernel))
      (nil 930 4 2))

end Study
