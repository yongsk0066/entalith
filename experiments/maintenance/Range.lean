import library.binary.Change

/- Exact scope of the affine substitution rule. Nothing in this experiment
   participates in verification. The proof constructs both matrices and the
   shift over arbitrary finite bit widths, without a choice of bases. -/
namespace Entalith.Binary.Change
open Projection

variable {m n k p q : Nat}

private def unit (i : Fin n) : Vec n := fun j => decide (i = j)

private theorem atUnit (u : Vec n) (i : Fin n) : dot u (unit i) = u i := by
  let value := fun l => parity (fun j => u j && unit i j) l
  -- Keep membership propositional. The default list membership decision
  -- through Fin's order package would introduce classical choice.
  suffices ∀ l : List (Fin n), l.Nodup →
      (i ∈ l → value l = u i) ∧ (i ∉ l → value l = false) from
    (this _ (List.nodup_finRange n)).1 (List.mem_finRange i)
  intro l
  induction l with
  | nil => exact fun _ => ⟨fun h => False.elim (List.not_mem_nil h), fun _ => rfl⟩
  | cons j xs ih =>
    intro good
    obtain ⟨absent, tail⟩ := List.nodup_cons.mp good
    obtain ⟨inside, outside⟩ := ih tail
    by_cases h : i = j
    · subst j
      refine ⟨fun _ => ?_, fun no => False.elim (no List.mem_cons_self)⟩
      change (u i && unit i i ^^ value xs) = u i
      rw [unit, decide_eq_true rfl, Bool.and_true, outside absent, Bool.xor_false]
    · have skip : value (j :: xs) = value xs := by
        change (u j && unit i j ^^ value xs) = value xs
        rw [unit, decide_eq_false h, Bool.and_false, Bool.false_xor]
      rw [skip]
      exact ⟨fun mem => inside ((List.mem_cons.mp mem).resolve_left h),
        fun no => outside (fun mem => no (List.mem_cons_of_mem _ mem))⟩

private theorem byColumn {a b : Matrix m n} (h : ∀ i, mul a (unit i) = mul b (unit i)) :
    a = b := by
  funext i j
  exact (atUnit (a i) j).symm.trans ((congrFun (h j) i).trans (atUnit (b i) j))

private theorem cancel (x y : Vec n) : plus (plus x y) y = x :=
  funext fun i => (show ∀ a b : Bool, (a ^^ b ^^ b) = a by decide) (x i) (y i)

private theorem assoc (x y z : Vec n) : plus (plus x y) z = plus x (plus y z) :=
  funext fun i => Bool.xor_assoc (x i) (y i) (z i)

private theorem commute (x y : Vec n) : plus x y = plus y x :=
  funext fun i => Bool.xor_comm (x i) (y i)

private theorem self (x : Vec n) : plus x x = zero :=
  funext fun i => (show ∀ a : Bool, (a ^^ a) = false by decide) (x i)

private theorem atZero (a : Matrix m n) : mul a zero = zero :=
  zero_of_plus ((congrArg (mul a) (plus_zero zero).symm).trans (mul_plus a zero zero))

private def update (b : Matrix n m) (v : Vec n) (row : Vec m) : Matrix n m :=
  fun j => if v j then plus (b j) row else b j

private theorem evaluate (b : Matrix n m) (v : Vec n) (row w : Vec m) :
    mul (update b v row) w = if dot row w then plus (mul b w) v else mul b w := by
  cases e : dot row w <;> funext j <;> cases h : v j <;>
    simp [mul, update, h, plus, dot_plus, e]

private def Fixes (a : Matrix m n) (b : Matrix n m) (v : Vec m) :=
  mul a (mul b v) = v

/-- Test membership in the fixed space using a coordinate of y + A B y.
    The separating row vanishes on every vector already fixed. -/
private theorem detect (a : Matrix m n) (b : Matrix n m) (y : Vec m) :
    Fixes a b y ∨ ∃ row, dot row y = true ∧ ∀ w, Fixes a b w → dot row w = false := by
  let miss := fun i => mul a (mul b y) i ^^ y i
  cases found : (List.finRange m).any miss with
  | false =>
    left
    unfold Fixes
    funext j
    have ok := List.any_eq_false.mp found j (List.mem_finRange j)
    exact Bool.xor_left_inj.mp ((Bool.eq_false_iff.mpr ok).trans (congrFun (self y) j).symm)
  | true =>
    obtain ⟨i, _, hi⟩ := List.any_eq_true.mp found
    let row := plus (combine (a i) b) (unit i)
    have test (w : Vec m) : dot row w = (mul a (mul b w) i ^^ w i) := by
      have col : dot (unit i) w = w i := by
        rw [← atUnit w i]
        exact congrArg (fun f => parity f (List.finRange m))
          (funext fun j => Bool.and_comm (unit i j) (w j))
      rw [dot_plus, dot_combine, col]
      rfl
    refine .inr ⟨row, (test y).trans hi, ?_⟩
    intro w fixed
    rw [test, show mul a (mul b w) = w from fixed]
    exact congrFun (self w) i

/-- Correct one column without losing any of the others. -/
private theorem extend (a : Matrix m n) (b : Matrix n m) (x : Vec n) :
    ∃ c, Fixes a c (mul a x) ∧ ∀ w, Fixes a b w → Fixes a c w := by
  let y := mul a x
  rcases detect a b y with fixed | ⟨row, one, rest⟩
  · exact ⟨b, fixed, fun _ h => h⟩
  refine ⟨update b (plus x (mul b y)) row, ?_, ?_⟩
  · change mul a (mul _ y) = y
    rw [evaluate, one, ite_eq_left rfl, commute, cancel]
  · intro w held
    unfold Fixes
    rw [evaluate, rest w held, ite_eq_right Bool.false_ne_true]
    exact held

private theorem sectionOnRange (a : Matrix m n) :
    ∃ b : Matrix n m, ∀ x, mul a (mul b (mul a x)) = mul a x := by
  have cols (l : List (Fin n)) : ∃ b, ∀ i ∈ l, Fixes a b (mul a (unit i)) := by
    induction l with
    | nil => exact ⟨fun _ => zero, by simp⟩
    | cons j rest ih =>
      obtain ⟨b, prior⟩ := ih
      obtain ⟨c, first, keep⟩ := extend a b (unit j)
      refine ⟨c, ?_⟩
      intro i mem
      rcases List.mem_cons.mp mem with rfl | later
      · exact first
      · exact keep _ (prior i later)
  obtain ⟨b, fixes⟩ := cols (List.finRange n)
  have aba : compose a (compose b a) = a := by
    apply byColumn
    intro i
    rw [mul_compose, mul_compose]
    exact fixes i (List.mem_finRange i)
  refine ⟨b, fun x => ?_⟩
  rw [← mul_compose b, ← mul_compose a, aba]

private theorem allTrue {f : Fin m → Bool} (h : ∀ i, f i = true) :
    Finite.all f = true := by
  suffices ∀ l, l ≤ m → Finite.below (fun i => if b : i < m then f ⟨i,b⟩ else false) l = true
    from this m (Nat.le_refl _)
  intro l
  induction l with
  | zero => exact fun _ => rfl
  | succ i ih =>
    intro hi
    rw [Finite.below, dite_eq_left (Nat.lt_of_succ_le hi), h, ih (Nat.le_of_succ_le hi)]
    rfl

private theorem checkedRows (a b : Matrix n m) :
    Finite.all (fun i => same (a i) (b i)) = true ↔ a = b := by
  constructor
  · exact fun h => funext fun i => equal (Finite.of_all h i)
  · rintro rfl
    exact allTrue (fun i => same_self (a i))

private theorem equalVec {x y : Vec n} (e : x = y) : same x y = true := by
  subst y
  exact same_self _

private theorem sameIndex (idx : Index n) : matchesIndex idx idx = true :=
  Bool.and_eq_true_iff.mpr ⟨Nat.beq_refl _, allTrue (fun _ => Nat.beq_refl _)⟩

/-- Unrestricted output coverage. Neither input here must satisfy its system. -/
def Covers (old : System m n k) (next : System p q k) : Prop :=
  ∀ w, ∃ v, old.output v = next.output w

private theorem lift (old : System m n k) (next : System p q k)
    (cover : Covers old next) (b : Matrix n k)
    (fix : ∀ u, mul old.f (mul b (mul old.f u)) = mul old.f u) :
    compose old.f (compose b next.f) = next.f := by
  apply byColumn
  intro i
  obtain ⟨v, hv⟩ := cover (unit i)
  obtain ⟨w, hw⟩ := cover zero
  have diff : mul old.f (plus v w) = mul next.f (unit i) := by
    rw [mul_plus]
    unfold System.output at hv hw
    rw [atZero, commute zero, plus_zero] at hw
    rw [← hw, ← assoc] at hv
    rw [plus_cancel hv, cancel]
  rw [mul_compose, mul_compose, ← diff, fix]

private theorem respects (s : System m n k) (answer : Vec k)
    (unique : Unique s.feasible s.output answer) {x y : Vec n}
    (sameInput : mul s.a x = mul s.a y) :
    mul s.f x = mul s.f y := by
  obtain ⟨w, hw⟩ := unique.1
  have inside : s.feasible (plus (plus w x) y) := by
    rw [System.feasible, mul_plus, mul_plus, sameInput, cancel]
    exact hw
  have agreed : s.output (plus (plus w x) y) = s.output w :=
    (unique.2 _ inside trivial).trans (unique.2 w hw trivial).symm
  rw [System.output, System.output, mul_plus, mul_plus] at agreed
  have eq := plus_cancel agreed
  rw [assoc] at eq
  have vanish := zero_of_plus eq.symm
  exact plus_cancel (vanish.trans (self _).symm)

/-- A successful direct factorization always exists when the guarantee is
    true, including when transport from a particular earlier reader fails. -/
theorem factors (s : System m n k) (answer : Vec k) :
    (∃ w, checkFactor s answer w = true) ↔ Unique s.feasible s.output answer := by
  constructor
  · rintro ⟨w, ok⟩
    exact (factor_sound s answer w ok).2
  · intro h
    obtain ⟨x, hx⟩ := h.1
    obtain ⟨r, restore⟩ := sectionOnRange s.a
    let mix := compose s.f r
    have linear : s.f = compose mix s.a := by
      apply byColumn
      intro i
      rw [mul_compose, show mix = compose s.f r from rfl, mul_compose]
      exact (respects s answer h (restore (unit i))).symm
    have value : plus (mul mix s.b) s.offset = answer := by
      rw [← show mul s.a x = s.b from hx, ← mul_compose, ← linear]
      exact h.2 x hx trivial
    refine ⟨⟨s.index, x, mix⟩, ?_⟩
    simp only [checkFactor, Bool.and_eq_true_iff]
    exact ⟨⟨⟨sameIndex _, equalVec hx⟩, (checkedRows _ _).mpr linear⟩, equalVec value⟩

theorem directions (s : System m n k) :
    (∃ w, checkDirection s w = true) ↔ Conflict s.feasible s.output := by
  constructor
  · rintro ⟨w, ok⟩
    exact (direction_sound s w ok).2
  · rintro ⟨x, y, hx, hy, diff⟩
    have kernel : mul s.a (plus x y) = zero := by
      rw [mul_plus, show mul s.a x = s.b from hx, show mul s.a y = s.b from hy, self]
    have observable : (!same (mul s.f (plus x y)) zero) = true := by
      rw [Bool.not_eq_true']
      apply Bool.eq_false_iff.mpr
      intro collapsed
      have vanish := equal collapsed
      rw [mul_plus] at vanish
      have sameReading : mul s.f x = mul s.f y := plus_cancel (vanish.trans (self _).symm)
      exact diff (congrArg (fun v => plus v s.offset) sameReading)
    refine ⟨⟨s.index, x, plus x y⟩, ?_⟩
    simp only [checkDirection, Bool.and_eq_true_iff]
    exact ⟨⟨⟨sameIndex _, equalVec hx⟩, equalVec kernel⟩, observable⟩

theorem contradictions (s : System m n k) :
    (∃ w, checkContradiction s w = true) ↔ ¬ ExistsIn s.feasible := by
  constructor
  · rintro ⟨w, ok⟩
    exact (contradiction_sound s w ok).2
  · intro empty
    obtain ⟨r, restore⟩ := sectionOnRange s.a
    rcases detect s.a r s.b with fixed | ⟨row, one, annihilate⟩
    · exact False.elim (empty ⟨mul r s.b, fixed⟩)
    have collapsed : combine row s.a = zero := by
      funext i
      rw [← atUnit (combine row s.a) i, dot_combine]
      exact annihilate _ (restore (unit i))
    refine ⟨⟨s.index, row⟩, ?_⟩
    simp only [checkContradiction, Bool.and_eq_true_iff]
    exact ⟨⟨sameIndex _, equalVec collapsed⟩, one⟩

/-- The parity test used to explain an impossible transfer concerns the
    unrestricted reader. It makes no claim that a sample is feasible. -/
theorem separated (s : System m n k) (v : Vec k) :
    (∃ row, combine row s.f = zero ∧ dot row (plus v s.offset) = true) ↔
      ¬ ∃ x, s.output x = v := by
  let t : System k n k := ⟨s.index, s.distinct, s.f, plus v s.offset, s.f, s.offset⟩
  have inputs : ExistsIn t.feasible ↔ ∃ x, s.output x = v := by
    apply exists_congr
    intro x
    change mul s.f x = plus v s.offset ↔ plus (mul s.f x) s.offset = v
    constructor
    · intro found
      rw [found, cancel]
    · intro found
      rw [← found, cancel]
  rw [← inputs, ← contradictions t]
  constructor
  · rintro ⟨row, vanishes, odd⟩
    refine ⟨⟨s.index, row⟩, ?_⟩
    simp only [checkContradiction, Bool.and_eq_true_iff]
    exact ⟨⟨sameIndex _, equalVec vanishes⟩, odd⟩
  · rintro ⟨w, ok⟩
    obtain ⟨both, odd⟩ := Bool.and_eq_true_iff.mp ok
    exact ⟨w.rows, equal (Bool.and_eq_true_iff.mp both).2, odd⟩

/-- An exact test for the existence of a substitution when the previous
    guarantee is known. A fresh proof and the same public answer alone do
    not suffice. The factorization must also preserve the reader globally. -/
theorem representable (old : System m n k) (next : System p q k) (answer : Vec k)
    (h : Unique old.feasible old.output answer) :
    (∃ d c z x, checkMap old next d c z x = true) ↔
    Unique next.feasible next.output answer ∧ Covers old next := by
  constructor
  · rintro ⟨d, c, z, x, ok⟩
    refine ⟨reuse old next d c z x answer h ok, ?_⟩
    obtain ⟨okRows, offset⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨_, linear⟩ := Bool.and_eq_true_iff.mp okRows
    have hd := (checkedRows (compose old.f d) next.f).mp linear
    intro w
    refine ⟨plus (mul d w) z, ?_⟩
    rw [System.output, System.output, mul_plus, ← mul_compose, hd, assoc, equal offset]
  · rintro ⟨current, cover⟩
    obtain ⟨x, hx⟩ := current.1
    obtain ⟨y, hy⟩ := h.1
    obtain ⟨b, fix⟩ := sectionOnRange old.f
    obtain ⟨r, restore⟩ := sectionOnRange next.a
    let d := compose b next.f
    let c := compose (compose old.a d) r
    let z := plus y (mul d x)
    have linear : compose old.f d = next.f := lift old next cover b fix
    have rows : compose old.a d = compose c next.a := by
      apply byColumn
      intro i
      unfold c d
      simp only [mul_compose]
      rw [respects next answer current (restore (unit i))]
    have rhs : plus (mul c next.b) (mul old.a z) = old.b := by
      unfold z
      rw [← show mul next.a x = next.b from hx, ← mul_compose, ← rows, mul_compose,
          commute, mul_plus, cancel]
      exact hy
    have offset : plus (mul old.f z) old.offset = next.offset := by
      have sameOutput : old.output y = next.output x :=
        (h.2 y hy trivial).trans (current.2 x hx trivial).symm
      unfold System.output at sameOutput
      unfold z
      rw [mul_plus, ← mul_compose, linear, commute (mul old.f y), assoc, sameOutput,
          ← assoc, self, commute zero, plus_zero]
    refine ⟨d, c, z, x, ?_⟩
    simp only [checkMap, Bool.and_eq_true_iff]
    exact ⟨⟨⟨⟨equalVec hx, (checkedRows _ _).mpr rows⟩, equalVec rhs⟩,
            (checkedRows _ _).mpr linear⟩, equalVec offset⟩

end Entalith.Binary.Change
