import Init

/- Independent checks for the two exact QR layouts in the study. The bit
   plane is row-major, first cell least significant. Bytes in a stream are
   most significant first. Each sequence has a leading length marker. -/
namespace Words

def field (x bits i : Nat) := (x >>> (bits * i)) &&& ((1 <<< bits) - 1)
def sized (x bits : Nat) := x >>> bits == 1

def fold (step : Nat → Nat → Nat) (init : Nat) : Nat → Nat
  | 0 => init
  | i + 1 => step i (fold step init i)

def reserved (n r c : Nat) : Bool :=
  r == 6 || c == 6 || (r < 9 && (c < 9 || c + 8 ≥ n)) ||
    (c < 9 && r + 8 ≥ n) ||
    (r + 9 ≥ n && r + 5 ≤ n && c + 9 ≥ n && c + 5 ≤ n)

def stripe (n plane pair start : Nat) : Nat :=
  let right := n - 1 - pair * 2
  let last := if right ≤ 6 then right - 1 else right
  fold (fun i acc =>
    let row := if pair % 2 == 0 then n - 1 - i/2 else i/2
    let col := last - i%2
    let mask := if n == 29 then col % 3 else (col + row) % 3
    let data := field plane 1 (n * row + col) ^^^ (if mask == 0 then 1 else 0)
    if reserved n row col then acc else acc * 2 + data) start (2*n)

def scan (n plane : Nat) := fold (stripe n plane) 1 (n/2)

def format (n plane : Nat) (copy : Bool) :=
  fold (fun i value =>
    let first := if i < 8 then (8, if i < 6 then i else i+1)
                 else (if i == 8 then 7 else 14-i, 8)
    let other := if i < 7 then (n-1-i, 8) else (8, n-15+i)
    let cell := if copy then other else first
    value * 2 + field plane 1 (n * cell.1 + cell.2)) 0 15

/-- Encode the five format bits with the pinned BCH polynomial and mask. -/
def formatWord (level mask : Nat) :=
  let data := (8 * level + mask) <<< 10
  let parity := fold (fun i a =>
    let shift := 4 - i
    if a.testBit (10 + shift) then a ^^^ (0x537 <<< shift) else a) data 5
  (data + parity) ^^^ 0x5412

def layout (n plane stream fmt : Nat) :=
  sized plane (n*n) && format n plane false == fmt && format n plane true == fmt &&
  scan n plane == stream <<< 7

/- Polynomial division over 8-bit coefficients, modulus 0x11d. Parallel
   lanes never carry into their neighbors. The high bit in each lane
   selects the reduction by 0x1d after shifting. -/
def twice (lanes x : Nat) :=
  ((x &&& (127 * lanes)) <<< 1) ^^^ (((x &&& (128 * lanes)) >>> 7) * 29)

def scale (lanes x y : Nat) : Nat → Nat
  | 0 => 0
  | i + 1 => (if y % 2 == 1 then x else 0) ^^^ scale lanes (twice lanes x) (y/2) i

def lanes (n : Nat) := ((1 <<< (8*n)) - 1) / 255

def generator (n : Nat) :=
  fold (fun i g =>
    let alpha := fold (fun _ => twice 1) 1 i
    (g <<< 8) ^^^ scale (lanes n) g alpha 8) 1 n

-- The divisors are computed separately from the two QR fixtures.
def gen26 := 0x1f633b7048862c7984d38ce189128d175e92a87444690924d2b5e
def gen22 := 0x159b383b0b6f413bd45281c891d7b43fd56dae61a91f5

def remainder (g size count word : Nat) :=
  fold (fun i rest =>
    let offset := (count-1-i)*8
    let factor := (rest >>> (size*8 + offset)) &&& 255
    rest ^^^ ((scale (lanes (size+1)) g factor 8) <<< offset)) word count

def byteSegment (payload : Nat) :=
  let body := payload - (1 <<< 120)
  let pad := 0xec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec
  (((0x140f <<< 120) + body) <<< 220) + pad

/-- Version 3, level M, mask 2. One 15-byte segment, a terminator,
    padding, 26 check bytes, seven zero remainder bits and both formats. -/
def accepts3 (plane stream words payload : Nat) :=
  sized payload 120 && sized words 352 && sized stream 560 &&
  words == byteSegment payload && stream >>> 208 == words &&
  layout 29 plane stream (formatWord 0 2) &&
  remainder gen26 26 44 (stream - (1 <<< 560)) == 0

/-- Version 5, level H, mask 3. The first two blocks have eleven
    data bytes each. The next two have twelve. All four carry 22 checks. -/
def byteAt (stream i : Nat) := field stream 8 (133-i)

def dataBlock (stream block : Nat) :=
  let front := fold (fun i acc => acc * 256 + byteAt stream (4*i+block)) 0 11
  if block < 2 then front else front * 256 + byteAt stream (42+block)

def parity5 (stream block : Nat) :=
  let data := dataBlock stream block
  let joined := fold (fun i acc => acc * 256 + byteAt stream (46+4*i+block)) data 22
  remainder gen22 22 (if block < 2 then 11 else 12) joined == 0

def words5 (s : Nat) :=
  (((((1 <<< 88) + dataBlock s 0) <<< 88) + dataBlock s 1) <<< 192) +
    (dataBlock s 2 <<< 96) + dataBlock s 3

-- Each of two pieces encodes a one-byte segment followed by a seven-byte
-- segment. The next byte is the terminator. Padding starts with 0xec.
def piece (x : Nat) :=
  (0x401 <<< 76) + ((x >>> 56) <<< 68) + (0x407 <<< 56) + field x 56 0

def segments5 (payload : Nat) :=
  let front := ((1 <<< 88) + piece (field payload 64 1)) <<< 88
  ((front + piece (field payload 64 0)) <<< 192) + 0xec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec11ec

def accepts5 (plane stream words payload : Nat) :=
  sized payload 128 && sized words 368 && sized stream 1072 &&
  words == segments5 payload && words == words5 stream &&
  layout 37 plane stream (formatWord 2 3) &&
  parity5 stream 0 && parity5 stream 1 && parity5 stream 2 && parity5 stream 3

theorem formats : formatWord 0 2 = 0x5e7c ∧ formatWord 2 3 = 0x19d0 := by
  constructor <;> rfl

/-- The compressed constants are the products of the first 26 and 22
    consecutive factors in the same coefficient representation. -/
theorem divisors : generator 26 = gen26 ∧ generator 22 = gen22 := by
  constructor <;> rfl

def every (f : Nat → Bool) : Nat → Bool
  | 0 => true
  | n + 1 => every f n && f n

theorem pointwise {f : Nat → Bool} {n : Nat} (done : every f n = true) :
    ∀ i, i < n → f i = true := by
  induction n with
  | zero => intro i hi; omega
  | succ n ih =>
    obtain ⟨prev, last⟩ := Bool.and_eq_true_iff.mp done
    intro i hi
    by_cases h : i = n
    · exact h.symm ▸ last
    · exact ih prev i (by omega)

end Words
