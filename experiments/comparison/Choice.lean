import Loom.MonadAlgebras.NonDetT.Basic

-- The same postcondition asks whether the returned bit is false.
def agrees (b : Bool) : Prop := b = false

open scoped TotalCorrectness.AngelicChoice in
theorem onePath : wp (pick (m := NonDetT Id) Bool) agrees := by
  rw [TotalCorrectness.AngelicChoice.MonadNonDet.wp_pick]
  exact (le_iSup agrees false : agrees false → iSup agrees) rfl

open scoped TotalCorrectness.DemonicChoice in
theorem notAllPaths : ¬ wp (pick (m := NonDetT Id) Bool) agrees := by
  rw [TotalCorrectness.DemonicChoice.MonadNonDet.wp_pick]
  intro h
  have bad : true = false := (iInf_le agrees true : iInf agrees → agrees true) h
  cases bad

open scoped PartialCorrectness.DemonicChoice in
theorem emptyPartial :
    wp (pickSuchThat (m := NonDetT Id) Bool (fun _ => False)) agrees := by
  rw [PartialCorrectness.DemonicChoice.MonadNonDet.wp_pickSuchThat]
  simp [LE.pure]

open scoped TotalCorrectness.DemonicChoice in
theorem emptyTotal :
    ¬ wp (pickSuchThat (m := NonDetT Id) Bool (fun _ => False)) agrees := by
  rw [TotalCorrectness.DemonicChoice.MonadNonDet.wp_pickSuchThat]
  simp [LE.pure]

#print axioms onePath
#print axioms notAllPaths
#print axioms emptyPartial
#print axioms emptyTotal
