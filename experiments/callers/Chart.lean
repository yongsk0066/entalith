import experiments.callers.Words

/- A receipt for the controlled V3 chart invocation. All pixels and all
   likelihood bit patterns are in the statement. The optical sampler is
   observed. Its floating point computation is outside this model. -/
namespace Chart
open Words

structure View where
  xy : Nat
  grid : Nat

structure Input where
  revision : Nat
  build : Nat
  raster : Nat
  config : Nat
  facets : Nat
  base : View
  zero : View
  east : View
  west : View
  south : View
  north : View

structure Hit where
  build : Nat
  report : Nat
  choices : Nat
  shifts : Nat
  final : View
  words : Nat
  payload : Nat

structure Evidence where
  picked : Nat
  words : Nat
  payload : Nat
  measured : Nat
  decoded : Nat
  bytes : Nat
  plane : Nat
  stream : Nat

-- The marker follows all fields. Capture each 16-bit field low end
-- first. The five translations are encoded by (u+1) + 3*(v+1).
def pack (fields : List Nat) := fields.foldr (fun v acc => v + (acc <<< 16)) 1

def revision := 0x132a1f7aeb52f8fdc4203a1220038c009104d770a
def config := pack [222, 222, 29, 42000, 36, 1, 32768, 64, 12, 4, 5, 3, 7, 1]
-- Joined, feasible, incomplete, unclipped, no budget or ledger stop,
-- combinations, checked, verified, dropped, unverified, V3, M, mask 2, no transpose.
def status := pack [1, 1, 0, 0, 0, 0, 25, 1, 1, 0, 0, 3, 0, 2, 0]

def facet (i : Nat) :=
  let r := i/29
  let c := i%29
  if reserved 29 r c then 0 else if c ≥ 19 then 2 else if c ≥ 9 then 1 else 0

def center (i : Nat) := (27 + 6 * (i%29)) + 256 * (27 + 6 * (i/29))

def view (s : Input) : Nat → View
  | 1 => s.east
  | 2 => s.west
  | 3 => s.south
  | 4 => s.north
  | _ => s.zero

def valid (v : View) := sized v.xy (16 * 841) && sized v.grid (32 * 841)

def supplied (s : Input) :=
  s.revision == revision && sized s.build 256 && s.config == config && sized s.facets (8*841) &&
  valid s.base && valid s.east && valid s.west && valid s.north && valid s.south &&
  s.base.xy == s.zero.xy && s.base.grid == s.zero.grid

def choices (s : Input) (h : Hit) :=
  s.build == h.build && h.report == status && valid h.final &&
  sized h.choices 32 && sized h.shifts 32 &&
  every (fun i =>
    let x := field h.choices 16 i
    x < 5 && field h.shifts 16 i == field s.config 16 (9 + x)) 2

def matchesCell (s : Input) (h : Hit) (plane i : Nat) :=
  let f := field s.facets 8 i
  let src := field s.base.xy 16 i
  let target := center i
  let v := if f == 0 then s.base else view s (field h.choices 16 (f-1))
  let xy := field h.final.xy 16 i
  let bits := field h.final.grid 32 i
  let magnitude := bits &&& 0x7fffffff
  f == facet i &&
    src == (if f == 1 then target - 6 else if f == 2 then target + 1536 else target) &&
    field s.east.xy 16 i == src + 6 && field s.west.xy 16 i == src - 6 &&
    field s.south.xy 16 i == src + 1536 && field s.north.xy 16 i == src - 1536 &&
    xy == field v.xy 16 i && xy == target && bits == field v.grid 32 i &&
    magnitude != 0 && magnitude < 0x7f800000 && field plane 1 i == bits >>> 31

/-- Repaint the entire synthetic raster, including both quiet borders.
    The first pixel is the low byte. Each optical cell is six by six. -/
def render (plane : Nat) : Nat :=
  let quiet := 245 * lanes 24
  let band := 245 * lanes (24*222)
  let copies := ((1 <<< (6*222*8)) - 1) / ((1 <<< (222*8)) - 1)
  let body := fold (fun r rows =>
    let line := fold (fun c pixels =>
      let color := if field plane 1 (29*r+c) == 1 then 10 else 245
      pixels + ((color * lanes 6) <<< (8*(24 + 6*c)))) quiet 29
    let wide := line + (quiet <<< (8*198))
    rows + ((wide * copies) <<< (8*222*(24+6*r)))) band 29
  (1 <<< (8*222*222)) + body + (band <<< (8*222*198))

def agrees (h : Hit) (w : Evidence) :=
  h.final.grid == w.picked && h.words == w.words && h.payload == w.payload &&
  h.final.grid == w.measured && h.words == w.decoded && h.payload == w.bytes

def check (s : Input) (h : Hit) (w : Evidence) :=
  supplied s && choices s h && agrees h w &&
  accepts3 w.plane w.stream h.words h.payload &&
  every (matchesCell s h w.plane) 841 && (render w.plane == s.raster)

/-- Keep the inputs as explicit indices. Comparing two receipts must
    not expand the decoding computation on a symbolic witness. -/
structure Joined (s : Input) (h : Hit) : Prop where
  setup : supplied s = true
  selected : choices s h = true
  evidence : ∃ w : Evidence, agrees h w = true ∧ accepts3 w.plane w.stream h.words h.payload = true ∧
    (∀ i, i < 841 → matchesCell s h w.plane i = true) ∧ render w.plane = s.raster

theorem certified (s : Input) (h : Hit) (w : Evidence) (ok : check s h w = true) : Joined s h := by
  simp only [check, Bool.and_eq_true_iff] at ok
  obtain ⟨⟨⟨⟨⟨setup, selected⟩, replay⟩, syntaxOk⟩, cells⟩, pixels⟩ := ok
  exact ⟨setup, selected, w, replay, syntaxOk, pointwise cells, Nat.eq_of_beq_eq_true pixels⟩

/-- In this layout the high nibble of zero-based data byte 16 is the
    last four bits of the payload. There are 27 later bytes and four
    terminator bits. Both byte strings carry a leading size marker. -/
def suffix (words : Nat) := (words / 2^220) % 16

theorem Joined.suffix_eq {s : Input} {h : Hit} (hit : Joined s h) :
    suffix h.words = h.payload % 16 := by
  obtain ⟨w, _, accepted, _⟩ := hit.evidence
  simp only [accepts3, sized, Bool.and_eq_true_iff] at accepted
  obtain ⟨⟨⟨⟨⟨⟨size, _⟩, _⟩, eq⟩, _⟩, _⟩, _⟩ := accepted
  rw [Nat.eq_of_beq_eq_true eq]
  have width := Nat.eq_of_beq_eq_true size
  rw [Nat.shiftRight_eq_div_pow] at width
  simp only [suffix, byteSegment, Nat.shiftLeft_eq]
  omega

/-- Transport a separately proved storage guarantee to the selected
    payload. Each caller must still establish that the observation covers
    these words and that it determines the indicated four bits. -/
theorem recover {s : Input} {h : Hit} (hit : Joined s h)
    (consistent : Nat → Prop) (observed : consistent h.words) (n : Nat)
    (determined : ∀ words, consistent words → suffix words = n) :
    h.payload % 16 = n :=
  hit.suffix_eq.symm.trans (determined _ observed)

end Chart
