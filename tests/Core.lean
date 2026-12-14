import Entalith

open Entalith.Core

namespace CoreTest

def bounded (k : Nat) : Claim Nat :=
  ⟨fun n => n ≤ k, fun _ => True, fun n => n ≤ k⟩

theorem bound (k : Nat) : Holds (bounded k) := fun _ h _ => h

example : Holds ⟨fun n : Nat => n = 1, fun _ => True, fun n => n ≤ 3⟩ := by
  apply (bound 3).restrict
  intro n eq
  subst n
  exact Nat.le_succ_of_le (Nat.le_succ 1)

example : ¬ Holds ⟨fun _ : Nat => True, fun _ => True, fun n => n ≤ 3⟩ :=
  fun h => (by decide : ¬ 4 ≤ 3) (h 4 trivial trivial)

example : ¬ Entails (bounded 3) (bounded 4) := by
  intro widening
  exact (by decide : ¬ 4 ≤ 3) (widening.scope 4 ⟨Nat.le_refl _, trivial⟩).1

def active : Claim Nat := ⟨fun _ => True, fun n => n = 3, fun n => n ≤ 3⟩
def follows : Claim Nat := ⟨fun _ => True, fun n => n ≤ 3, fun n => n ≤ 4⟩

theorem useAssumption : Holds ⟨active.domain, active.assumes, follows.guarantees⟩ := by
  have a : Holds active := fun n _ h => Nat.le_of_eq h
  have b : Holds follows := fun _ _ h => Nat.le_succ_of_le h
  exact a.discharge b (fun _ _ => trivial) (fun _ _ g => g)

example : ¬ Holds ⟨active.domain, fun _ => True, follows.guarantees⟩ :=
  fun h => (by decide : ¬ 5 ≤ 4) (h 5 trivial trivial)

example : ¬ Realized (⟨fun _ : Bool => False, fun _ => True, fun _ => True⟩ : Claim Bool) :=
  fun ⟨_, h, _⟩ => h

example {X : Type} {a b c : Claim X} (ab : Entails a b) (bc : Entails b c)
    (ha : Holds a) (hc : Realized c) : Holds c ∧ Realized a :=
  ⟨entailment_sound (ab.trans bc) ha, (ab.trans bc).realized hc⟩

example {X Y Z : Type} {a : Claim X} {b : Claim Y} {c : Claim Z}
    {r : X → Y → Prop} {s : Y → Z → Prop} (ab : Bridge a b r) (bc : Bridge b c s)
    (hc : Holds c) (ha : Realized a) : Holds a ∧ Realized c :=
  ⟨bridge_sound (ab.trans bc) hc, (ab.trans bc).realized ha⟩

def square : Checker Nat Nat (fun n => ∃ m : Nat, m * m = n) where
  check n m := decide (m * m = n)
  sound _ m yes := ⟨m, of_decide_eq_true yes⟩

example : ∃ m : Nat, m * m = 25 := (square.rule 25 5).rebuild rfl
example : ¬ (square.rule 26 5).needs := by
  change ¬ (decide (5 * 5 = (26 : Nat))) = true
  decide

example {I : Type} {g : I → Prop} (proof : ∀ i, g i) : ∀ i, g i :=
  (Rule.forallOf fun i => Rule.close (proof i)).rebuild (fun _ => trivial)

end CoreTest
