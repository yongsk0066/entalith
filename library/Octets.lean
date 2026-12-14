namespace Entalith.Octets

/-- The first byte occupies the low eight bits. A final 01 byte outside the
    payload preserves length, including any trailing zeros. -/
def pack : List Nat → Nat
  | [] => 1
  | b :: bs => b + (pack bs <<< 8)

def drop (bytes n : Nat) : Nat := bytes >>> (8 * n)

def atOffset (bytes n : Nat) : Fin 256 :=
  ⟨drop bytes n % 256, Nat.mod_lt _ (by decide)⟩

def sized (bytes n : Nat) : Bool := drop bytes n == 1

/-- Consume only the indicated octets. The tail keeps its length marker. -/
def strip (bytes : Nat) : List Nat → Option Nat
  | [] => some bytes
  | b :: bs =>
    if bytes ≥ 256 && bytes % 256 == b then strip (bytes >>> 8) bs else none

end Entalith.Octets
