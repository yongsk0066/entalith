import library.binary.View

/- Independent statements for the board example. No import of the source
   reader, solver, graph, transport or command-line implementation. -/
namespace Fork
open Entalith Entalith.Observation

private theorem atInput {s : Source} {g : Observation.Map} {a : Nat}
    (result : Contract s.epoch g.rows.length a [⟨s, g⟩])
    (x : Binary.Vec s.inputs) (hx : s.system.feasible x) :
    g.run (s.system.output x) = bits g.rows.length a := by
  let sample : Sample := ⟨⟨s,g⟩, x⟩
  have inside : permitted s.epoch [⟨s, g⟩] sample := ⟨.head _, rfl, hx⟩
  funext i
  have e := congrFun (result.2 sample inside trivial) i
  change Observation.read sample i.val = _ at e
  unfold Observation.read at e
  exact (dite_eq_left (show i.val < sample.branch.view.rows.length from i.isLt)).symm.trans e

/-- Exact test for replacing a view when the projection is fixed. Necessity
    uses the provider's existence witness. No vacuous projection can travel. -/
theorem view_iff {s : Source} {v : Nat} (raw : Raw s v) (g : Observation.Map) (a : Nat) :
    Contract s.epoch g.rows.length a [⟨s, g⟩] ↔
    g.run (bits s.project.rows.length v) = bits g.rows.length a := by
  constructor
  · intro result
    obtain ⟨x, hx⟩ := raw.2.1
    have fixed : s.system.output x = bits _ v := raw.2.2 x hx trivial
    rw [← fixed]
    exact atInput result x hx
  · intro mapsTo
    have yes : maps s.epoch g.rows.length a s g v = true := by
      unfold maps
      rw [mapsTo, Binary.same_self]
      exact Bool.and_eq_true_iff.mpr ⟨Bool.and_eq_true_iff.mpr ⟨Nat.beq_refl _, Nat.beq_refl _⟩, rfl⟩
    exact agree _ _ _ _ _ (cons _ _ _ _ _ (observe _ _ _ _ _ _ raw yes) (nil _ _ _))

theorem consumers {s : Source} {v : Nat} (raw : Raw s v)
    (questions : List (Observation.Map × Nat)) :
    (∀ q ∈ questions, Contract s.epoch q.1.rows.length q.2 [⟨s, q.1⟩]) ↔
    ∀ q ∈ questions, q.1.run (bits s.project.rows.length v) = bits q.1.rows.length q.2 :=
  ⟨fun h q mem => (view_iff raw _ _).mp (h q mem),
   fun h q mem => (view_iff raw _ _).mpr (h q mem)⟩

private theorem represent (n : Nat) (x : Binary.Vec n) :
    ∃ v, bits n v = x := by
  induction n with
  | zero => exact ⟨0, funext (fun i => Fin.elim0 i)⟩
  | succ n ih =>
    obtain ⟨v, hv⟩ := ih (fun i => x i.succ)
    have low : (x 0).toNat < 2 ^ 1 := by cases x 0 <;> decide
    refine ⟨2 ^ 1 * v + (x 0).toNat, funext ?_⟩
    refine Fin.cases ?_ (fun i => ?_)
    · change Nat.testBit _ 0 = x 0
      rw [Nat.testBit_two_pow_mul_add v low]
      cases x 0 <;> rfl
    · change Nat.testBit _ (i.val + 1) = x i.succ
      rw [Nat.testBit_two_pow_mul_add v low, ite_eq_right (Nat.not_lt_of_ge (Nat.le_add_left 1 i.val))]
      exact congrFun hv i

/-- The views together distinguish all projections of the specified width.
    This can be checked without referring to the provider's equations. -/
def Separates (n : Nat) (qs : List (Observation.Map × Nat)) : Prop :=
  ∀ x y : Binary.Vec n, (∀ q ∈ qs, q.1.run x = q.1.run y) → x = y

/-- For any common source, a nonempty separating family of independent
    contracts suffices to reconstruct a single shared judgment. -/
theorem sharing_iff (s : Source) (qs : List (Observation.Map × Nat))
    (one : ∃ q, q ∈ qs) (separates : Separates s.project.rows.length qs) :
    (∀ q ∈ qs, Contract s.epoch q.1.rows.length q.2 [⟨s, q.1⟩]) ↔
    ∃ v, Raw s v ∧ ∀ q ∈ qs, q.1.run (bits s.project.rows.length v) = bits q.1.rows.length q.2 := by
  constructor
  · intro all
    obtain ⟨first, present⟩ := one
    obtain ⟨⟨b, x⟩, hb, _, hx⟩ := (all first present).1
    have eq : b = ⟨s, first.1⟩ := List.mem_singleton.mp hb
    subst b
    obtain ⟨v, value⟩ := represent _ (s.system.output x)
    have raw : Raw s v := by
      refine ⟨⟨rfl, fun i j => ⟨Fin.ext, congrArg Fin.val⟩⟩, ⟨x, hx⟩, ?_⟩
      intro y hy _
      change s.system.output y = bits _ v
      rw [value]
      apply separates
      intro q mem
      exact (atInput (all q mem) y hy).trans (atInput (all q mem) x hx).symm
    exact ⟨v, raw, (consumers raw qs).mp all⟩
  · rintro ⟨_, raw, mapsTo⟩
    exact (consumers raw qs).mpr mapsTo

def pair : Source := ⟨42, 3, 4, [3, 12], 1, ⟨[15, 12], 2⟩⟩
def alarm : Observation.Map := ⟨[3], 1⟩
def service : Observation.Map := ⟨[2], 1⟩
def clock : Branch := ⟨⟨6, 20, 2, [3], 1, ⟨[3], 0⟩⟩, ⟨[1], 0⟩⟩

private theorem distinguish (f : Observation.Map)
    (injective : ∀ x y : Binary.Vec 2, f.run x = f.run y → x 1 = y 1 → x 0 = y 0)
    (bias u v : Nat) : Separates 2 [(f, u), (⟨[2], bias⟩, v)] := by
  intro x y agreeOn
  have left := agreeOn (f, u) (.head _)
  have r := agreeOn (⟨[2], bias⟩, v) (.tail _ (.head _))
  have right := congrFun (Binary.plus_cancel r) ⟨0, Nat.zero_lt_succ 0⟩
  have row (z : Binary.Vec 2) : Binary.mul (matrix 2 [2]) z ⟨0, by decide⟩ = z 1 := by
    have eq : Binary.mul (matrix 2 [2]) z ⟨0, by decide⟩ = (false ^^ (z 1 ^^ false)) := rfl
    simpa only [Bool.xor_false, Bool.false_xor] using eq
  have second : x 1 = y 1 := (row x).symm.trans (right.trans (row y))
  funext i
  match i with
  | ⟨0, _⟩ => exact injective x y left second
  | ⟨1, _⟩ => exact second

theorem boardViews (u v : Nat) : Separates 2 [(alarm, u), (service, v)] := by
  apply distinguish alarm _ 1 u v
  intro x y eq second
  have h := congrFun eq ⟨0, by decide⟩
  change ((x 0 ^^ (x 1 ^^ false)) ^^ true) = ((y 0 ^^ (y 1 ^^ false)) ^^ true) at h
  rw [second] at h
  exact Bool.xor_left_inj.mp (Bool.xor_left_inj.mp h)

theorem fieldViews (u v : Nat) :
    Separates 2 [(⟨[1], 0⟩, u), (⟨[2], 0⟩, v)] := by
  apply distinguish ⟨[1], 0⟩ _ 0 u v
  intro x y eq _
  have h := congrFun eq ⟨0, by decide⟩
  change ((x 0 ^^ false) ^^ false) = ((y 0 ^^ false) ^^ false) at h
  simpa only [Bool.xor_false] using h

theorem reading : Raw pair 3 := certified pair 3 ⟨42, 3, 2, [3, 2]⟩ rfl

theorem replacement : Raw pair 3 := certified pair 3 ⟨42, 3, 1, [3, 2]⟩ rfl

theorem alarmResult : Contract 42 1 1 [⟨pair, alarm⟩] :=
  (view_iff reading alarm 1).mpr (Binary.equal rfl)

theorem serviceResult : Contract 42 1 0 [⟨pair, service⟩] :=
  (view_iff reading service 0).mpr (Binary.equal rfl)

theorem pulseResult : Contract 6 1 1 [clock] :=
  agree _ _ _ _ _ (cons _ _ _ _ _ (certifiedView _ _ _ _ ⟨6, 20, 1, [1]⟩ rfl) (nil _ _ _))

def edited : Source := {pair with project := ⟨[7, 12], 2⟩}

theorem lostProjection (p : Nat) : ¬ Raw edited p := by
  have conflict : Projection.Conflict edited.system.feasible edited.system.output := by
    refine ⟨bits 4 1, bits 4 13, Binary.equal rfl, Binary.equal rfl, ?_⟩
    intro eq
    have bad := congrFun eq ⟨0, by decide⟩
    change true = false at bad
    contradiction
  exact fun h => conflict.excludes _ h.2

theorem lostAlarm (p : Nat) : ¬ Contract 42 1 p [⟨edited, alarm⟩] := by
  intro result
  let x : Sample := ⟨⟨edited, alarm⟩, bits 4 1⟩
  let y : Sample := ⟨⟨edited, alarm⟩, bits 4 13⟩
  have hx : edited.system.feasible (bits 4 1) := Binary.equal rfl
  have hy : edited.system.feasible (bits 4 13) := Binary.equal rfl
  have left := result.2 x ⟨.head _, rfl, hx⟩ trivial
  have right := result.2 y ⟨.head _, rfl, hy⟩ trivial
  have bad := congrFun (left.trans right.symm) ⟨0, by decide⟩
  change Observation.read x 0 = Observation.read y 0 at bad
  have distinct : Observation.read x 0 ≠ Observation.read y 0 := by decide
  exact distinct bad

/-- Failure to import the old proof does not refute every consumer's goal. -/
theorem alternateService : Contract 42 1 0 [⟨edited, service⟩] :=
  agree _ _ _ _ _ (cons _ _ _ _ _
    (certifiedView _ _ _ _ ⟨42, 3, 1, [2]⟩ rfl) (nil _ _ _))

end Fork
