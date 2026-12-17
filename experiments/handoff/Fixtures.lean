import experiments.handoff.Packed

/- The caller supplies matrices in row order, coefficient zero first.
   Only for controlled computations. This is not a packet decoder. -/
namespace Entalith.Binary.Fixtures

private def idx (n id : Nat) : Index n := ⟨id, Fin.val⟩

private def matrix (m n bits : Nat) : Matrix m n :=
  fun i j => bits.testBit (i.val * n + j.val)

private def model (m n k a b f u : Nat) : System m n k :=
  ⟨idx n 1, fun _ _ h => Fin.ext h, matrix m n a, b.testBit ∘ Fin.val,
   matrix k n f, u.testBit ∘ Fin.val⟩

private def proof (m n k key w h : Nat) : Factor m n k :=
  ⟨idx n key, w.testBit ∘ Fin.val, matrix k m h⟩

def individual (m n k a b f u key w h y : Nat) : Bool :=
  checkFactor (model m n k a b f u) (y.testBit ∘ Fin.val) (proof m n k key w h)

def packed (m n k a b f u key w h y : Nat) : Bool :=
  Packed.packedCheck (model m n k a b f u) (y.testBit ∘ Fin.val) (proof m n k key w h)

end Entalith.Binary.Fixtures
