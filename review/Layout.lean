/- Manually transcribed mathematical views of the observed lookup. Addresses
   are naturals. No compiler, decoder or instruction semantics are assumed. -/
namespace Layout

abbrev Byte := Fin 256
abbrev Index := Fin 512
abbrev Memory := Nat → Byte

def expBase : Nat := 1048576
def logBase : Nat := expBase + 512
def endAddress : Nat := 17 * 65536

structure Tables where
  exp : Index → Byte
  log : Byte → Byte

def intact (t : Tables) (m : Memory) : Prop :=
  (∀ i : Index, m (expBase + i.val) = t.exp i) ∧
  (∀ i : Byte, m (logBase + i.val) = t.log i)

def index (x y : Byte) : Index :=
  ⟨x.val + y.val, Nat.add_lt_add x.isLt y.isLt⟩

def byArray (t : Tables) (a b : Byte) : Byte :=
  if a = 0 ∨ b = 0 then 0 else t.exp (index (t.log a) (t.log b))

def offset (m : Memory) (a b : Byte) :=
  (m (logBase + a.val)).val + (m (logBase + b.val)).val

def byAddress (m : Memory) (a b : Byte) : Byte :=
  if a = 0 ∨ b = 0 then 0 else m (expBase + offset m a b)

def Fits : Prop := ∀ (m : Memory) (a b : Byte),
  logBase + a.val < endAddress ∧ logBase + b.val < endAddress ∧
  offset m a b < 512 ∧ expBase + offset m a b < endAddress ∧ endAddress < 2 ^ 32

def Representable : Prop := ∀ t, ∃ m, intact t m
def Preserves : Prop := ∀ t m, intact t m → ∀ a b, byArray t a b = byAddress m a b

def Agreement : Prop := Representable ∧ Fits ∧ Preserves

end Layout
