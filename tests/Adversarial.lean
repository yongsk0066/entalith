import proofs.Reader

-- Only the negative test runner can register this module. Importing an unused
-- axiom must not pollute a good proof. Using it through a wrapper must fail.
namespace Adversarial

axiom retainedLaw : Reader.Right

theorem aliasLaw : Reader.Right := retainedLaw
theorem hidden : Reader.Right := aliasLaw

theorem choice : Reader.Right := by
  cases Classical.em Reader.Right with
  | inl proof => exact proof
  | inr no => exact False.elim (no Reader.right)

theorem clean : Reader.Right := Reader.right

-- Same definition after unfolding, different reviewed declaration.
def AliasRight : Prop := Reader.Right
theorem renamed : AliasRight := Reader.right

theorem duplicate (a b : Reader.Right) : Reader.Right := And.left (And.intro a b)

-- Check the dependency walker directly, independently of rule registration.
opaque opaqueFact : Reader.Right := Reader.right
theorem viaOpaque : Reader.Right := opaqueFact

opaque opaqueLaw : Reader.Right := retainedLaw
theorem throughOpaque : Reader.Right := opaqueLaw

theorem computed : 1 + 1 = 2 := by native_decide

unsafe def unsafeValue : Nat := 42
partial def partialValue (n : Nat) : Nat :=
  if n = 0 then 0 else partialValue (n - 1)

theorem viaPartial : Reader.Right :=
  (And.intro (Eq.refl (partialValue 1)) Reader.right).2

theorem viaNative : Reader.Right :=
  (And.intro computed Reader.right).2

end Adversarial

namespace Adversarial

-- The theorem alone is clean. The argument contributes a dependency even
-- though the theorem discards it. This must be audited at the use site.
def hiddenInput : Nat := (fun _ : Reader.Right => 17) retainedLaw
def cleanInput : Nat := 17
theorem ignoreInput (_epoch : Nat) : Reader.Right := Reader.right

set_option linter.defProp false in
def proofInput : Reader.Right := Reader.right
theorem useInput (proof : Reader.Right) : Reader.Right := proof

-- A record in Type may carry a proof. The dependency policy applies to
-- the record even when specialization hides the field from the signature.
structure Evidence where
  exposure : Nat
  law : Reader.Right

def cleanBox : Evidence := ⟨17, Reader.right⟩
def hiddenBox : Evidence := ⟨17, retainedLaw⟩
theorem unbox (packet : Evidence) : Reader.Right := packet.law

end Adversarial
