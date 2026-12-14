import library.Join

namespace Branch
open Entalith.Join

structure State where
  value : Int
  epoch : Nat
  memory : Nat → Bool

def move (i : Nat) (side : Bool) (s : State) : State :=
  ⟨if side then s.value + i else s.value - i, s.epoch + 1,
    fun addr => if addr = i then side else s.memory addr⟩

def origin (s t : State) := t = s
def next (i : Nat) := push move i
def Post := State → Prop

def Need (xs : List Nat) (s : State) (Q : Post) : Prop :=
  ∀ t, collect move xs (origin s) t → Q t

def Goal (xs : List Nat) : Prop :=
  ∀ (s : State) (Q : Post), Need xs s Q → expand move Q xs s

theorem first (s : State) : origin s s := rfl

theorem take (i : Nat) (side : Bool) (P : Post) (s : State) (h : P s) :
    next i P (move i side s) := ⟨s,h,side,rfl⟩

theorem fork (i : Nat) (is : List Nat) (Q : Post) (s : State)
    (a : expand move Q is (move i true s)) (b : expand move Q is (move i false s)) :
    expand move Q (i::is) s := ⟨a,b⟩

theorem shared (xs : List Nat) : Goal xs :=
  fun s Q k => (rule move xs (origin s) Q).rebuild k s rfl

/-- The exact summary leaves the same decisions for every postcondition,
    even one observing the original memory or epoch. -/
theorem faithful (xs : List Nat) (s : State) (Q : Post) :
    expand move Q xs s ↔ Need xs s Q :=
  ⟨fun h => (exact_join move xs (origin s) Q).mp (fun _ eq => eq.symm ▸ h),
   shared xs s Q⟩

def zero : State := ⟨0,0,fun _ => false⟩

theorem interval_loses :
    expand move (fun t => t.value ≠ 0) [1,2] zero ∧
    ¬ (∀ t : State, -3 ≤ t.value ∧ t.value ≤ 3 → t.value ≠ 0) := by
  refine ⟨⟨⟨?_,?_⟩,⟨?_,?_⟩⟩,fun h => h zero ⟨by decide,by decide⟩ rfl⟩ <;> rw [expand] <;> decide

end Branch
