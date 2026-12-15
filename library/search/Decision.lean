import library.Intervals
import library.search.Frontier

namespace Entalith.Search
open Projection

inductive Answer where
  | unique (byte : Nat)
  | conflict
  | inconsistent
  deriving DecidableEq, BEq, Repr

variable {X : Type}

def Holds (out : X → Nat) (a : Answer) (w : X → Prop) : Prop :=
  match a with
  | .unique byte => Unique w out byte
  | .conflict => Conflict w out
  | .inconsistent => ¬ ExistsIn w

namespace Frontier

def lower (f : Frontier X) (x : X) := x ∈ f.seen
def outer (f : Frontier X) (x : X) := x ∈ f.upper

theorem ordered (f : Frontier X) : ∀ x, f.lower x → f.outer x :=
  fun _ h => List.mem_append.mpr (.inl h)

/-- Only seen worlds can witness existence or conflict. A pending world can
    still block a unique answer. None means the endpoints leave a gap. -/
def infer (out : X → Nat) (f : Frontier X) : Option Answer :=
  match f.seen with
  | [] => if f.upper.isEmpty then some .inconsistent else none
  | x :: _ =>
    if f.seen.any (fun y => decide (out x ≠ out y)) then some .conflict
    else if f.upper.all (fun y => decide (out y = out x)) then some (.unique (out x))
    else none

variable {out : X → Nat} {a : Answer} {f : Frontier X}

theorem sound (ok : infer out f = some a) : Forced f.lower f.outer (Holds out a) := by
  unfold infer at ok
  split at ok
  · split at ok <;> try contradiction
    rename_i empty
    cases ok
    apply (forced_empty_iff f.ordered).mpr
    rintro ⟨x,h⟩
    unfold outer at h
    rw [List.isEmpty_iff.mp empty] at h
    contradiction
  · rename_i x xs seen
    have head : f.lower x := by rw [lower, seen]; exact List.mem_cons_self
    split at ok
    · rename_i rival
      cases ok
      obtain ⟨y,hy,ne⟩ := List.any_eq_true.mp rival
      exact (forced_conflict_iff f.ordered out).mpr ⟨x,y,head,hy,of_decide_eq_true ne⟩
    · split at ok <;> try contradiction
      rename_i same
      cases ok
      exact (forced_unique_iff f.ordered out (out x)).mpr
        ⟨⟨x,head⟩, fun y hy _ => show out y = out x from of_decide_eq_true (List.all_eq_true.mp same y hy)⟩

theorem complete (forced : Forced f.lower f.outer (Holds out a)) : infer out f = some a := by
  cases a with
  | unique b =>
    obtain ⟨⟨z,hz⟩,all⟩ := (forced_unique_iff f.ordered out b).mp forced
    unfold infer
    split
    · rename_i none
      exact False.elim (List.not_mem_nil (none ▸ (show z ∈ f.seen from hz)))
    · rename_i x xs seen
      have hx : x ∈ f.seen := by rw [seen]; exact List.mem_cons_self
      have eq : out x = b := all x (f.ordered x hx) trivial
      have aligned : ∀ y, y ∈ f.upper → out y = out x :=
        fun y hy => (all y hy trivial).trans eq.symm
      have same : f.upper.all (fun y => decide (out y = out x)) = true :=
        List.all_eq_true.mpr (fun y hy => decide_eq_true (aligned y hy))
      split
      · rename_i diff
        obtain ⟨y,hy,ne⟩ := List.any_eq_true.mp diff
        exact False.elim (of_decide_eq_true ne (aligned y (f.ordered y hy)).symm)
      · rw [eq]
  | conflict =>
    obtain ⟨u,v,hu,hv,ne⟩ := (forced_conflict_iff f.ordered out).mp forced
    unfold infer
    split
    · rename_i none
      exact False.elim (List.not_mem_nil (none ▸ (show u ∈ f.seen from hu)))
    · rename_i x _ _
      apply ite_eq_left
      apply List.any_eq_true.mpr
      by_cases eq : out x = out u
      · exact ⟨v,hv,decide_eq_true (fun h => ne (eq.symm.trans h))⟩
      · exact ⟨u,hu,decide_eq_true eq⟩
  | inconsistent =>
    have empty := (forced_empty_iff f.ordered).mp forced
    have none : f.upper = [] := by
      cases eq : f.upper with
      | nil => rfl
      | cons x _ => exact False.elim (empty ⟨x,by rw [outer, eq]; exact List.mem_cons_self⟩)
    unfold infer
    split
    · rw [none]; rfl
    · rename_i x _ seen
      exact False.elim (empty ⟨x, f.ordered x (by rw [lower, seen]; exact List.mem_cons_self)⟩)

theorem unknown (h : infer out f = none) (a : Answer) :
    ¬ Forced f.lower f.outer (Holds out a) := by
  intro forced
  have confirmed := complete forced
  rw [h] at confirmed
  contradiction

/-- Some set between the two endpoints supports the requested answer.
    Even when no answer is forced, a particular request can be impossible. -/
def permits (out : X → Nat) (f : Frontier X) : Answer → Bool
  | .unique b =>
    f.upper.any (fun x => decide (out x = b)) && f.seen.all (fun x => decide (out x = b))
  | .conflict => f.upper.any (fun x => f.upper.any (fun y => decide (out x ≠ out y)))
  | .inconsistent => f.seen.isEmpty

theorem permits_iff : permits out f a = true ↔
    ∃ w, (∀ x, f.lower x → w x) ∧ (∀ x, w x → f.outer x) ∧ Holds out a w := by
  cases a with
  | unique b =>
    constructor
    · intro h
      obtain ⟨hit,all⟩ := Bool.and_eq_true_iff.mp h
      obtain ⟨x,hx,eq⟩ := List.any_eq_true.mp hit
      -- Take exactly the members of the upper set that give b.
      refine ⟨fun y => f.outer y ∧ out y = b, ?_, fun _ hy => hy.1,
        ⟨x,hx,of_decide_eq_true eq⟩, fun _ hy _ => hy.2⟩
      exact fun y hy => ⟨f.ordered y hy, of_decide_eq_true (List.all_eq_true.mp all y hy)⟩
    · rintro ⟨w,lo,hi,⟨x,hx⟩,agree⟩
      exact Bool.and_eq_true_iff.mpr
        ⟨List.any_eq_true.mpr ⟨x,hi x hx,decide_eq_true (agree x hx trivial)⟩,
         List.all_eq_true.mpr (fun y hy => decide_eq_true (agree y (lo y hy) trivial))⟩
  | conflict =>
    constructor
    · intro h
      obtain ⟨x,hx,other⟩ := List.any_eq_true.mp h
      obtain ⟨y,hy,diff⟩ := List.any_eq_true.mp other
      exact ⟨f.outer,f.ordered,fun _ h => h,x,y,hx,hy,of_decide_eq_true diff⟩
    · rintro ⟨w,_,hi,x,y,hx,hy,diff⟩
      exact List.any_eq_true.mpr ⟨x,hi x hx,
        List.any_eq_true.mpr ⟨y,hi y hy,decide_eq_true diff⟩⟩
  | inconsistent =>
    constructor
    · intro h
      refine ⟨f.lower,fun _ h => h,f.ordered,?_⟩
      rintro ⟨x,hx⟩
      rw [lower, List.isEmpty_iff.mp h] at hx
      contradiction
    · rintro ⟨w,lo,_,empty⟩
      apply List.isEmpty_iff.mpr
      cases e : f.seen with
      | nil => rfl
      | cons x _ => exact False.elim (empty ⟨x,lo x (by rw [lower,e]; exact List.mem_cons_self)⟩)

theorem refutes_iff : permits out f a = false ↔
    Forced f.lower f.outer (fun w => ¬ Holds out a w) := by
  constructor
  · intro h w lo hi yes
    have allowed : permits out f a = true := permits_iff.mpr ⟨w,lo,hi,yes⟩
    rw [h] at allowed
    contradiction
  · intro forced
    cases h : permits out f a with
    | false => rfl
    | true =>
      obtain ⟨w,lo,hi,yes⟩ := permits_iff.mp h
      exact False.elim (forced w lo hi yes)

/-- A proof can stop at a forced answer or a refutation of this request. -/
def settled (out : X → Nat) (f : Frontier X) (a : Answer) : Bool :=
  decide (infer out f = some a) || !permits out f a

theorem settled_iff : settled out f a = true ↔
    Forced f.lower f.outer (Holds out a) ∨ Forced f.lower f.outer (fun w => ¬ Holds out a w) := by
  have yes : infer out f = some a ↔ Forced f.lower f.outer (Holds out a) := ⟨sound,complete⟩
  simp only [settled, Bool.or_eq_true, decide_eq_true_eq, Bool.not_eq_true', yes, refutes_iff]

end Frontier
namespace Space

/-- A direct decision on the supplied alternatives. No queue, summary or
    search history enters this route. -/
def direct (d : Space X) : Answer → Bool
  | .unique b =>
    d.worlds.any d.hit && d.worlds.all (fun x => !d.hit x || decide (d.output x = b))
  | .conflict =>
    d.worlds.any (fun x => d.hit x && d.worlds.any
      (fun y => d.hit y && decide (d.output x ≠ d.output y)))
  | .inconsistent => !(d.worlds.any d.hit)

theorem exclusion {d : Space X} {a : Answer} {w : X → Prop}
    (link : ∀ x, w x ↔ d.Feasible x) (ok : d.direct a = true) : Holds d.output a w := by
  cases a with
  | unique b =>
    obtain ⟨seen,all⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨x,hx,hit⟩ := List.any_eq_true.mp seen
    refine Projection.exclusion ⟨x,(link x).mpr ⟨hx,hit⟩⟩ ?_
    rintro ⟨y,hy,ne⟩
    obtain ⟨mem,yes⟩ := (link y).mp hy
    have same := List.all_eq_true.mp all y mem
    simp only [yes, Bool.not_true, Bool.false_or, decide_eq_true_iff] at same
    exact ne same
  | conflict =>
    obtain ⟨x,hx,pair⟩ := List.any_eq_true.mp ok
    obtain ⟨first,other⟩ := Bool.and_eq_true_iff.mp pair
    obtain ⟨y,hy,last⟩ := List.any_eq_true.mp other
    obtain ⟨second,ne⟩ := Bool.and_eq_true_iff.mp last
    exact ⟨x,y,(link x).mpr ⟨hx,first⟩,(link y).mpr ⟨hy,second⟩,of_decide_eq_true ne⟩
  | inconsistent =>
    intro existsWorld
    obtain ⟨x,hx⟩ := existsWorld
    have found := (link x).mp hx
    have yes : d.worlds.any d.hit = true := List.any_eq_true.mpr ⟨x,found⟩
    simp [direct, yes] at ok

end Space
end Entalith.Search
