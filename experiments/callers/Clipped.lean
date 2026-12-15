import experiments.callers.Chart

/- Two invocations on the *same* 9 by 9 family. All entries are +10
   or -10, so one sign per cell is lossless for this controlled input. -/
namespace Clipped
open Words

structure Space where
  revision : Nat
  build : Nat
  base : Nat
  left : Nat
  right : Nat
  options : Nat

structure Return where
  report : Nat
  choice : Nat
  raw : Nat

def config (s : Space) :=
  s.revision == Chart.revision && sized s.build 256 &&
  sized s.base 1369 && sized s.left 1369 && sized s.right 1369 &&
  sized s.options (18 * 1369) && (s.left &&& s.right) == 1 <<< 1369

def option (s : Space) (i : Nat) := field s.options 1369 i

def merge (s : Space) (a b : Nat) :=
  let mask := (1 <<< 1369) - 1
  let fixed := s.base &&& (mask ^^^ ((s.left ||| s.right) &&& mask))
  (1 <<< 1369) ||| fixed ||| (option s a &&& s.left) ||| (option s (9+b) &&& s.right)

def Permitted (s : Space) (output : Nat) : Prop :=
  ∃ a b grid stream words, a < 9 ∧ b < 9 ∧ grid = merge s a b ∧
    accepts5 grid stream words output = true

def Absent (s : Space) := ∀ value, ¬ Permitted s value

-- Feasible, no screen or collisions, retain/verify caps, clipped,
-- incomplete, no stop, then the eight search counters in caps.rs.
def miss := Chart.pack [1, 0, 0, 64, 12, 1, 0, 0, 0, 81, 0, 0, 0, 81, 12, 17, 52]
def late := Chart.pack [1, 0, 0, 81, 81, 0, 0, 0, 0, 81, 0, 0, 0, 81, 81, 0, 0]

def check (s : Space) (m h : Return) (grid stream words : Nat) :=
  config s && m.report == miss && m.choice == 1 && m.raw == 1 &&
  h.report == late && h.choice == Chart.pack [8, 8] &&
  grid == merge s 8 8 && accepts5 grid stream words h.raw

structure Witness (s : Space) (m : Return) (t : Space) (h : Return) : Prop where
  same : s = t
  setup : config s = true
  clipped : m.report = miss
  unselected : m.choice = 1
  noBytes : m.raw = 1
  completedChecks : h.report = late
  selected : h.choice = Chart.pack [8, 8]
  admitted : Permitted s h.raw
  remaining : ¬Absent s

theorem counterexample (s : Space) (m h : Return) (grid stream words : Nat)
    (ok : check s m h grid stream words = true) : Witness s m s h := by
  simp only [check, Bool.and_eq_true_iff] at ok
  obtain ⟨⟨⟨⟨⟨⟨⟨setup, first⟩, unset⟩, empty⟩, second⟩, found⟩, joined⟩, accepted⟩ := ok
  have permit : Permitted s h.raw :=
    ⟨8, 8, grid, stream, words, by decide, by decide, Nat.eq_of_beq_eq_true joined, accepted⟩
  exact ⟨rfl, setup, Nat.eq_of_beq_eq_true first, Nat.eq_of_beq_eq_true unset,
    Nat.eq_of_beq_eq_true empty, Nat.eq_of_beq_eq_true second, Nat.eq_of_beq_eq_true found,
    permit, fun no => no h.raw permit⟩

end Clipped
