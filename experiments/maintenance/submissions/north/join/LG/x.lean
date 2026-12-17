import library.binary.View

namespace Study
open Entalith.Observation

def stored : Branch :=
  ⟨⟨911, 91, 12, [2352, 864, 1728, 1152, 32, 2065, 290, 580, 1160], 166,
     ⟨[1, 2, 4, 8], 0⟩⟩, ⟨[1, 2, 4, 8], 0⟩⟩

def evidence : Witness := ⟨911, 91, 3729, [47, 78, 140, 264]⟩

theorem result : Contract 911 4 1 [stored] :=
  agree 911 4 1 stored []
    (cons 911 4 1 stored []
      (certifiedView 911 4 1 stored evidence (by decide +kernel))
      (nil 911 4 1))

end Study
