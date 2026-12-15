import library.search.Scheduler

namespace Entalith.Search

/-- A finite domain supplies a precise result function and a one-sided
    screening test. A later link must relate this result to the caller. -/
structure Space (X : Type) where
  worlds : List X
  key : X → Nat
  result : X → Nat
  accepts : Nat → Bool
  screen : X → Bool
  output : X → Nat

variable {X : Type}

def Space.hit (d : Space X) (x : X) : Bool := d.accepts (d.result x)
def Space.Feasible (d : Space X) (x : X) := x ∈ d.worlds ∧ d.hit x = true
def Space.Sound (d : Space X) := ∀ x, d.Feasible x → d.screen x = true

inductive Work where
  | split (count : Nat)
  | narrow (retained : List Nat)
  | prune
  | witness (value : Nat)
  deriving Repr

inductive Failure where
  | refused (why : Denial)
  | noRegion | splitPoint | retention | feasible | singleton | wrongValue | outside
  deriving Repr

structure Frontier (X : Type) where
  queue : List (List X)
  seen : List X
  deriving Repr

namespace Frontier

def start (xs : List X) : Frontier X := ⟨if xs.isEmpty then [] else [xs], []⟩

def upper (f : Frontier X) := f.seen ++ f.queue.flatten

def front (d : Space X) (f : Frontier X) : Option Nat :=
  (f.queue.head?.bind List.head?).map d.key

/-- Returned fragments replace exactly the reserved region. A split builds
    both pieces. A summary must name every survivor, in order. -/
def replace (d : Space X) (xs : List X) : Work → Except Failure (Frontier X)
  | .split n =>
    if n = 0 ∨ xs.length ≤ n then .error .splitPoint
    else .ok ⟨[xs.take n, xs.drop n], []⟩
  | .narrow retained =>
    let ys := xs.filter d.screen
    if ys.map d.key ≠ retained then .error .retention
    else .ok (start ys)
  | .prune =>
    if xs.any d.hit then .error .feasible else .ok ⟨[], []⟩
  | .witness v =>
    match xs with
    | [x] =>
      if d.result x ≠ v then .error .wrongValue
      else if !d.accepts v then .error .outside
      else .ok ⟨[], [x]⟩
    | _ => .error .singleton

def settle (d : Space X) (f : Frontier X) (work : Work) : Except Failure (Frontier X) :=
  match f.queue with
  | [] => .error .noRegion
  | xs :: more =>
    match replace d xs work with
    | .error why => .error why
    | .ok part => .ok ⟨part.queue ++ more, part.seen ++ f.seen⟩

structure Covers (d : Space X) (f : Frontier X) : Prop where
  lower : ∀ x, x ∈ f.seen → d.Feasible x
  domain : ∀ x, x ∈ f.upper → x ∈ d.worlds
  upper : ∀ x, d.Feasible x → x ∈ f.upper

theorem start_upper (xs : List X) : (start xs).upper = xs := by
  cases xs <;> simp [start, upper]

theorem initial (d : Space X) : Covers d (start d.worlds) := by
  refine ⟨fun _ h => (nomatch h), ?_, ?_⟩
  · rw [start_upper]
    exact fun _ h => h
  · rw [start_upper]
    exact fun _ h => h.1

/-- A local proof obligation for each work result. In particular a world
    discarded from the old region cannot be feasible. -/
structure Refines (d : Space X) (xs : List X) (part : Frontier X) : Prop where
  realized : ∀ x, x ∈ part.seen → x ∈ xs ∧ d.hit x = true
  subset : ∀ x, x ∈ part.upper → x ∈ xs
  keeps : ∀ x, x ∈ xs → d.Feasible x → x ∈ part.upper

theorem refines {d : Space X} {xs : List X} {work : Work} {part : Frontier X}
    (sound : d.Sound) (ok : replace d xs work = .ok part) : Refines d xs part := by
  cases work with
  | split n =>
    simp only [replace, guard_ok, Except.ok.injEq] at ok
    obtain ⟨_,rfl⟩ := ok
    refine ⟨by simp, ?_, ?_⟩
    · simp [upper]
    · simp [upper]
      exact fun _ h _ => h
  | narrow ids =>
    simp only [replace, guard_ok, Except.ok.injEq] at ok
    obtain ⟨_,rfl⟩ := ok
    refine ⟨fun _ h => (nomatch h), ?_, ?_⟩
    · rw [start_upper]
      exact fun _ h => (List.mem_filter.mp h).1
    · rw [start_upper]
      exact fun x h hx => List.mem_filter.mpr ⟨h, sound x hx⟩
  | prune =>
    simp only [replace, guard_ok, Except.ok.injEq] at ok
    obtain ⟨none,rfl⟩ := ok
    refine ⟨by simp, by simp [upper], ?_⟩
    exact fun x h hx => False.elim (none (List.any_eq_true.mpr ⟨x,h,hx.2⟩))
  | witness value =>
    simp only [replace] at ok
    split at ok <;> try contradiction
    rename_i x
    simp only [guard_ok, ne_eq, Decidable.not_not, Bool.not_eq_true', Bool.not_eq_false,
      Except.ok.injEq] at ok
    obtain ⟨rfl,hit,rfl⟩ := ok
    refine ⟨?_, by simp [upper], ?_⟩
    · intro y h
      obtain rfl := List.mem_singleton.mp h
      exact ⟨List.mem_singleton_self _, hit⟩
    · simp [upper]

private theorem merge {d : Space X} {xs : List X} {more : List (List X)}
    {seen : List X} {part : Frontier X}
    (prior : Covers d ⟨xs :: more, seen⟩) (ok : Refines d xs part) :
    Covers d ⟨part.queue ++ more, part.seen ++ seen⟩ := by
  have was : ∀ x, x ∈ seen ∨ x ∈ xs ∨ x ∈ more.flatten → x ∈ d.worlds := by
    simpa [upper] using prior.domain
  have still : ∀ x, x ∈ (Frontier.mk (part.queue ++ more) (part.seen ++ seen)).upper ↔
      x ∈ part.upper ∨ x ∈ seen ∨ x ∈ more.flatten := by
    intro x
    simp only [upper, List.mem_append, List.flatten_append]
    exact or_or_or_comm
  constructor
  · intro x h
    rcases List.mem_append.mp h with new | old
    · obtain ⟨mem,hit⟩ := ok.realized x new
      exact ⟨was x (.inr (.inl mem)),hit⟩
    · exact prior.lower x old
  · intro x h
    rcases (still x).mp h with member | old | rest
    · exact was x (.inr (.inl (ok.subset x member)))
    · exact was x (.inl old)
    · exact was x (.inr (.inr rest))
  · intro x h
    apply (still x).mpr
    have old := prior.upper x h
    simp only [upper, List.flatten_cons, List.mem_append] at old
    rcases old with done | active | rest
    · exact .inr (.inl done)
    · exact .inl (ok.keeps x active h)
    · exact .inr (.inr rest)

theorem preserve {d : Space X} {f next : Frontier X} {work : Work}
    (sound : d.Sound) (prior : Covers d f) (ok : settle d f work = .ok next) :
    Covers d next := by
  obtain ⟨queue,seen⟩ := f
  cases queue with
  | nil => contradiction
  | cons xs more =>
    simp only [settle] at ok
    split at ok <;> try contradiction
    rename_i part returned
    cases ok
    exact merge prior (refines sound returned)

end Frontier
end Entalith.Search
