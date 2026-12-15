/- Installed only in the independent review that adds a profile. -/
namespace Spare

def Fits (n : Nat) : Prop := n < 16

def Four : Prop := Fits 4

theorem nibble : Four := by
  unfold Four Fits
  decide

end Spare
