import library.wasm.Execution
import library.wasm.Module

namespace Entalith.Wasm.Trace

/-- External operations and expected observations. An address in a host
    read or write is a byte offset. A grow specifies a successful grow. -/
inductive Event where
  | call (x y value : Nat)
  | trap (x y : Nat)
  | write (addr value : Nat)
  | byte (addr value : Nat)
  | grow (pages : Nat)
  | pages (count : Nat)
  deriving BEq, Repr

def extend (m : Memory) (pages : Nat) : Memory :=
  ⟨m.size + 65536 * pages, fun i => if i < m.size then m.data i else 0⟩

theorem extend_preserves (m : Memory) (n : Nat) : (extend m n).Extends m :=
  ⟨Nat.le_add_right ..,fun _ h => ite_eq_left h⟩

theorem extend_zero (m : Memory) (n i : Nat) (fresh : m.size ≤ i) :
    (extend m n).data i = 0 := ite_eq_right (Nat.not_lt.mpr fresh)

/-- Host actions have no implicit effect on the program counter. The host
    regains control after each invocation, even one ending in a trap. -/
inductive Action where
  | invoke (x y : Word) (expected : Option Nat)
  | host (after : Option Memory)

def args (x y : Nat) (expected : Option Nat) : Action :=
  if hx : x < 2^32 then
    if hy : y < 2^32 then .invoke ⟨x,hx⟩ ⟨y,hy⟩ expected else .host none
  else .host none

def action (m : Memory) : Event → Action
  | .call x y v => args x y (some v)
  | .trap x y => args x y none
  | .write a b => .host (if a < m.size then
      if h : b < 256 then some (m.put a ⟨b,h⟩) else none
    else none)
  | .byte a b => .host (if a < m.size ∧ (m.data a).val = b then some m else none)
  | .grow n => .host (if (extend m n).size ≤ 2^32 then some (extend m n) else none)
  | .pages n => .host (if m.size = 65536*n then some m else none)

def observe (expected : Option Nat) : Outcome → Option Memory
  | .returned v m => if expected = some v.val then some m else none
  | .trap m => if expected = none then some m else none
  | .exhausted | .invalid => none

/-- No budget occurs in the judgment. -/
def Effect (c : Code) (m next : Memory) (e : Event) : Prop :=
  match action m e with
  | .host after => after = some next
  | .invoke x y want => ∃ cost out, Executes c m x y cost out ∧ observe want out = some next

inductive Follows (c : Code) : Memory → List Event → Memory → Prop where
  | nil (m : Memory) : Follows c m [] m
  | cons {m mid last : Memory} {e : Event} {es : List Event}
      (head : Effect c m mid e) (tail : Follows c mid es last) : Follows c m (e::es) last

def advance (c : Code) (m : Memory) (e : Event) : Option Memory :=
  match action m e with
  | .host after => after
  | .invoke x y want => observe want (invoke c m c.bound x y)

theorem advance_iff {c : Code} (ok : WellTyped c) (m next : Memory) (e : Event) :
    advance c m e = some next ↔ Effect c m next e := by
  unfold advance Effect
  cases action m e with
  | host => exact Iff.rfl
  | invoke x y want =>
    obtain ⟨cost,out,h,bound⟩ := ok.total m x y
    simp only [h.budget, ite_eq_left bound]
    constructor
    · exact fun observed => ⟨cost,out,h,observed⟩
    · rintro ⟨_,_,other,observed⟩
      exact (h.unique other).2.symm ▸ observed

def scan (c : Code) (m : Memory) : List Event → Option Memory
  | [] => some m
  | e :: es => (advance c m e).bind fun next => scan c next es

theorem scan_append (c : Code) (m : Memory) (xs ys : List Event) :
    scan c m (xs ++ ys) = (scan c m xs).bind (fun mid => scan c mid ys) := by
  induction xs generalizing m with
  | nil => rfl
  | cons e es ih =>
    simp only [List.cons_append, scan, Option.bind_assoc, ih]

theorem scan_iff {c : Code} (ok : WellTyped c) (m last : Memory) (es : List Event) :
    scan c m es = some last ↔ Follows c m es last := by
  induction es generalizing m with
  | nil =>
    constructor
    · intro h; cases h; exact .nil _
    · intro h; cases h; rfl
  | cons e es ih =>
    rw [scan,Option.bind_eq_some_iff]
    constructor
    · rintro ⟨mid,head,tail⟩
      exact .cons ((advance_iff ok m mid e).mp head) ((ih mid).mp tail)
    · intro h
      cases h with
      | @cons _ mid _ _ _ head tail =>
        exact ⟨mid,(advance_iff ok m mid e).mpr head, (ih mid).mpr tail⟩

/-- The build label indexes the statement. Evidence authenticates only
    the binary and the specified finite trace. -/
inductive Contract (build name : List Nat) (image : Nat) (events : List Event) : Prop where
  | intro {xs : List Nat} {mod : Module} {m last : Memory}
      (identity : Octets.encode xs = some image)
      (moduleOk : Describes name xs mod)
      (fresh : instantiate mod = some m)
      (observations : Follows mod.code m events last)

/-- The checker has a finite admission policy. The meaning of an
    execution is independent of that policy. -/
def maxOps : Nat := 128

def InProfile (name : List Nat) (image : Nat) : Prop :=
  ∃ mod, decodeModule name image = some mod ∧ mod.code.bound ≤ maxOps

def start (name : List Nat) (image : Nat) : Option (Code × Memory) := do
  let mod ← decodeModule name image
  if mod.code.bound ≤ maxOps then return (mod.code, ← instantiate mod) else none

def check (name : List Nat) (image : Nat) (events : List Event) : Bool :=
  ((start name image).bind fun (c,m) => scan c m events).isSome

theorem checked (build name : List Nat) (image : Nat) (events : List Event)
    (h : check name image events = true) : InProfile name image ∧ Contract build name image events := by
  obtain ⟨last,h⟩ := Option.isSome_iff_exists.mp h
  obtain ⟨⟨c,m⟩,init,steps⟩ := Option.bind_eq_some_iff.mp h
  obtain ⟨mod,parsed,ready⟩ := Option.bind_eq_some_iff.mp init
  obtain ⟨xs,enc,desc⟩ := (decoded_iff name image mod).mp parsed
  change (if mod.code.bound ≤ maxOps then _ else none) = some (c,m) at ready
  split at ready
  · obtain ⟨mem,fresh,pair⟩ := Option.bind_eq_some_iff.mp ready
    cases pair
    exact ⟨⟨mod, parsed, by assumption⟩, .intro enc desc fresh ((scan_iff desc.2 _ _ _).mp steps)⟩
  · contradiction

theorem verified (build name : List Nat) (image : Nat) (events : List Event)
    (h : check name image events = true) : Contract build name image events :=
  (checked build name image events h).2

theorem complete {build name : List Nat} {image : Nat} {events : List Event}
    (admitImage : InProfile name image) (h : Contract build name image events) :
    check name image events = true := by
  cases h with
  | @intro xs mod m last enc desc fresh follows =>
    obtain ⟨decoded, ok, bound⟩ := admitImage
    have accepted := (decoder_correspondence name enc mod).mpr desc
    have eq := Option.some.inj (ok.symm.trans accepted)
    subst decoded
    have ran := (scan_iff desc.2 m last events).mpr follows
    simp [check, start, accepted, bound, fresh, ran]

end Entalith.Wasm.Trace
