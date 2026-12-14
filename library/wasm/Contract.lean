import library.wasm.Execution
import library.wasm.Module

namespace Entalith.Wasm

/-- A stateful ABI for the two-i32, one-i32 fragment. Initial layout and
    call preconditions are independent requirements. -/
structure Interface where
  name : List Nat
  layout : Module → Memory → Prop
  ready : Memory → Prop
  post : Memory → Word → Word → Word → Memory → Prop

namespace Interface

/-- A normal call. Its postcondition describes the actual result memory,
    including every required frame condition. -/
def Return (s : Interface) (c : Code) (m : Memory) (x y v : Word) (next : Memory) : Prop :=
  (∃ n, Executes c m x y n (.returned v next)) ∧ s.post m x y v next ∧ s.ready next

def Calls (s : Interface) (c : Code) : Prop :=
  ∀ m, s.ready m → ∀ x y, ∃ v next, s.Return c m x y v next

def Stable (s : Interface) (change : Memory → Memory → Prop) : Prop :=
  ∀ {m next}, s.ready m → change m next → s.ready next

/-- The first result must exist, even if no change is permitted. The
    second call may depend on that result and on the caller's state. -/
def Pair (s : Interface) (c : Code) (change : Memory → Memory → Prop) : Prop :=
  ∀ m, s.ready m → ∀ x y, ∃ v next, s.Return c m x y v next ∧
    ∀ after, change next after → s.ready after ∧
      ∀ a b, ∃ w last, s.Return c after a b w last

/-- The external conclusion contains only the byte grammar, declarative
    typing, initialization and unbudgeted executions. -/
def Contract (s : Interface) (bytes : Nat) (change : Memory → Memory → Prop) : Prop :=
  ∃ xs mod initial, Octets.encode xs = some bytes ∧ Describes s.name xs mod ∧
    instantiate mod = some initial ∧ s.layout mod initial ∧ s.ready initial ∧
    s.Pair mod.code change

/-- A local verification condition for a total normal-call contract. -/
def Condition (s : Interface) (c : Code) (fuel : Nat) : Prop :=
  ∀ m, s.ready m → ∀ x y, ∃ v next, invoke c m fuel x y = .returned v next ∧
    s.post m x y v next ∧ s.ready next

theorem checked {s : Interface} {c : Code} {fuel : Nat} (ok : WellTyped c)
    (vc : s.Condition c fuel) : s.Calls c := by
  intro m pre x y
  obtain ⟨v,next,computed,post⟩ := vc m pre x y
  obtain ⟨n,execution,_⟩ := (evaluation_iff ok (by intro h; contradiction)).mp computed
  exact ⟨v,next,⟨n,execution⟩,post⟩

def Decoded (s : Interface) (bytes : Nat) (mod : Module) :=
  decodeModule s.name bytes = some mod

def Installed (s : Interface) (mod : Module) :=
  ∃ m, instantiate mod = some m ∧ s.layout mod m ∧ s.ready m

theorem verify {s : Interface} {bytes : Nat} {mod : Module} {fuel : Nat}
    (decoded : s.Decoded bytes mod) (execution : s.Condition mod.code fuel) :
    s.Calls mod.code := by
  obtain ⟨_,_,_,typing⟩ := (decoded_iff s.name bytes mod).mp decoded
  exact checked typing execution

theorem compose {s : Interface} {mod : Module} {change : Memory → Memory → Prop}
    (first : s.Calls mod.code) (frame : s.Stable change) (second : s.Calls mod.code) :
    s.Pair mod.code change := by
  intro m ok x y
  obtain ⟨v,next,returned⟩ := first m ok x y
  refine ⟨v,next,returned,?_⟩
  intro after host
  have usable := frame returned.2.2 host
  exact ⟨usable,second after usable⟩

theorem link {s : Interface} {bytes : Nat} {mod : Module} {change : Memory → Memory → Prop}
    (decoded : s.Decoded bytes mod)
    (initial : s.Installed mod)
    (pair : s.Pair mod.code change) : s.Contract bytes change := by
  obtain ⟨xs,encoded,syn⟩ := (decoded_iff s.name bytes mod).mp decoded
  obtain ⟨m,inst,layout,ready⟩ := initial
  exact ⟨xs,mod,m,encoded,syn,inst,layout,ready,pair⟩

/-- No second result or trap can accompany a proved return. -/
theorem Return.forces {s : Interface} {c : Code} {m next : Memory} {x y v : Word}
    (cert : s.Return c m x y v next) {n : Nat} {out : Outcome}
    (actual : Executes c m x y n out) : out = .returned v next := by
  obtain ⟨_,run⟩ := cert.1
  exact (actual.unique run).2

end Interface
end Entalith.Wasm
