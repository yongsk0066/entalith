import library.binary.View

namespace Study
open Entalith.Observation

def clock : Branch :=
  ⟨⟨6, 20, 2, [3], 1, ⟨[3], 0⟩⟩, ⟨[1], 0⟩⟩

def evidence : Witness := ⟨6, 20, 1, [1]⟩

theorem result : Contract 6 1 1 [clock] :=
  agree 6 1 1 clock []
    (cons 6 1 1 clock []
      (certifiedView 6 1 1 clock evidence (by decide +kernel))
      (nil 6 1 1))

end Study
