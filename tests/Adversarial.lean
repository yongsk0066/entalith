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

end Adversarial
