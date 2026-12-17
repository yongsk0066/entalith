import experiments.handoff.Factor

/- A joint correspondence is a stronger demand than individual reachability.
   No sample or map in this file asserts an actual execution history. -/
namespace Entalith.Binary.Change.History

variable {m n k p q r : Nat}

def translate (d : Matrix n q) (z : Vec n) (x : Vec q) := plus (mul d x) z

def columns (samples : Fin r → Vec n) : Matrix n r := fun i j => samples j i

def prepend (b : Bool) (v : Vec q) : Vec (q+1) := fun i => Fin.cases b v i

def augmented (samples : Fin r → Vec q) : Matrix (q+1) r :=
  columns fun i => prepend true (samples i)

private theorem masks (f : Vec (q+1)) (ids : List (Fin q)) :
    parity f (ids.map Fin.succ) = parity (fun i => f i.succ) ids := by
  induction ids with
  | nil => rfl
  | cons i ids ih => rw [List.map_cons, parity, parity, ih]

private theorem unroll (h : Matrix n (q+1)) (x : Vec q) :
    mul h (prepend true x) =
      plus (mul (fun i j => h i j.succ) x) (fun i => h i 0) := by
  funext i
  simp only [mul, dot, List.finRange_succ (n := q), parity, masks, prepend, Fin.cases_succ,
             Fin.cases_zero, Bool.and_true, plus]
  exact Bool.xor_comm _ _

private theorem translateColumns (d : Matrix n q) (z : Vec n) (xs : Fin r → Vec q) :
    columns (fun j => translate d z (xs j)) =
      compose (fun i => prepend (z i) (d i)) (augmented xs) := by
  funext i j
  change _ = mul (fun i => prepend (z i) (d i)) (prepend true (xs j)) i
  rw [unroll]
  rfl

/-- Agreement on the selected pairs determines every image in their affine span. -/
theorem determine (xs : Fin r → Vec q) (d e : Matrix n q) (z w : Vec n)
    (agree : ∀ j, translate d z (xs j) = translate e w (xs j))
    (x : Vec q) (span : ∃ t, mul (augmented xs) t = prepend true x) :
    translate d z x = translate e w x := by
  obtain ⟨t, hx⟩ := span
  have same : columns (fun j => translate d z (xs j)) =
      columns (fun j => translate e w (xs j)) :=
    funext fun i => funext fun j => congrFun (agree j) i
  rw [translateColumns, translateColumns] at same
  have h := congrArg (fun f => mul f t) same
  simp only [mul_compose, hx, unroll] at h
  exact h

private theorem xor_self (u : Vec n) : plus u u = zero :=
  funext fun i => (show ∀ a : Bool, (a ^^ a) = false by decide) (u i)

private theorem rearrange (a b c d : Vec n) :
    plus (plus a b) (plus c d) = plus (plus a c) (plus b d) :=
  funext fun _ => (show ∀ a b c d : Bool, ((a ^^ b) ^^ (c ^^ d)) =
    ((a ^^ c) ^^ (b ^^ d)) by decide) _ _ _ _

private theorem atZero (a : Matrix m n) : mul a zero = zero := by
  apply zero_of_plus (x := mul a zero)
  rw [← mul_plus, plus_zero]

private theorem select (j : Fin r) : ∃ t : Vec r, ∀ u, dot u t = u j := by
  induction r with
  | zero => exact Fin.elim0 j
  | succ r ih =>
    refine Fin.cases ?_ (fun i => ?_) j
    · refine ⟨prepend true zero, fun u => ?_⟩
      have h : dot (fun i : Fin r => u i.succ) zero = false :=
        congrFun (atZero (fun _ : Fin 1 => fun i : Fin r => u i.succ)) 0
      rw [dot, List.finRange_succ, parity, masks]
      change (u 0 && true ^^ dot (fun i : Fin r => u i.succ) zero) = _
      rw [Bool.and_true, h, Bool.xor_false]
    · obtain ⟨t, ht⟩ := ih i
      refine ⟨prepend false t, fun u => ?_⟩
      rw [dot, List.finRange_succ, parity, masks]
      change (u 0 && false ^^ dot (fun j : Fin r => u j.succ) t) = _
      rw [Bool.and_false, Bool.false_xor, ht]

/-- One affine map fits the pairs exactly when it fits all odd XORs of their columns. -/
theorem oddImages (xs : Fin r → Vec q) (ys : Fin r → Vec n) (d : Matrix n q) (z : Vec n) :
    (∀ j, translate d z (xs j) = ys j) ↔
      ∀ t, dot (fun _ => true) t = true →
        translate d z (mul (columns xs) t) = mul (columns ys) t := by
  constructor
  · intro agrees t odd
    have all : columns (fun j => translate d z (xs j)) = columns ys :=
      funext fun i => funext fun j => congrFun (agrees j) i
    have one : mul (augmented xs) t = prepend true (mul (columns xs) t) := by
      funext i
      exact Fin.cases odd (fun _ => rfl) i
    rw [translateColumns] at all
    rw [← all, mul_compose, one, unroll]
    rfl
  · intro all j
    obtain ⟨t, ht⟩ := select j
    have applyX : mul (columns xs) t = xs j := funext fun i => ht (columns xs i)
    have applyY : mul (columns ys) t = ys j := funext fun i => ht (columns ys i)
    rw [← applyX, ← applyY]
    exact all t (ht (fun _ => true))

/-- Feasibility and the selected images are two instances of the same obligation. -/
theorem pairCheck (now : System p q k) (xs : Fin r → Vec q) (ys : Fin r → Vec n)
    (d : Matrix n q) (z : Vec n) :
    (∀ j, now.feasible (xs j) ∧ translate d z (xs j) = ys j) ↔
      ∀ t, dot (fun _ => true) t = true →
        now.feasible (mul (columns xs) t) ∧
        translate d z (mul (columns xs) t) = mul (columns ys) t := by
  have feasible (x) : now.feasible x ↔ translate now.a now.b x = zero := by
    change mul now.a x = now.b ↔ plus (mul now.a x) now.b = zero
    exact ⟨fun h => by rw [h, xor_self], fun h => plus_cancel (h.trans (xor_self _).symm)⟩
  have zeros (t : Vec r) : mul (columns (fun _ => (zero : Vec p))) t = zero :=
    funext fun _ => dot_zero t
  constructor
  · intro ok t odd
    have h := (oddImages xs (fun _ => zero) now.a now.b).mp
      (fun j => (feasible _).mp (ok j).1) t odd
    exact ⟨(feasible _).mpr (h.trans (zeros _)),
      (oddImages xs ys d z).mp (fun j => (ok j).2) t odd⟩
  · intro ok j
    exact ⟨(feasible _).mpr ((oddImages xs (fun _ => zero) now.a now.b).mpr
      (fun t odd => ((feasible _).mp (ok t odd).1).trans (zeros t).symm) j),
      (oddImages xs ys d z).mpr (fun t odd => (ok t odd).2) j⟩

private theorem split {a b : Matrix m n} {u v : Vec m}
    (h : ∀ x, plus (mul a x) u = plus (mul b x) v) : a = b ∧ u = v := by
  have first := h zero
  rw [atZero, atZero] at first
  have eq : u = v := by
    funext i
    exact Bool.xor_right_inj.mp (congrFun first i)
  subst v
  exact ⟨matrix_ext fun x => plus_cancel (h x), rfl⟩

/-- Expose the equations on arbitrary inputs, including both constants. -/
theorem equations (old : System m n k) (now : System p q k) (c : Matrix m p)
    (d : Matrix n q) (z : Vec n) (x : Vec q) :
    checkMap old now d c z x = true ↔
      now.feasible x ∧
      (∀ u, plus (mul old.a (translate d z u)) old.b = mul c (plus (mul now.a u) now.b)) ∧
      (∀ u, old.output (translate d z u) = now.output u) := by
  have rhs (a b t : Vec m) : plus b a = t ↔ plus a t = b := by
    constructor
    · rintro rfl
      exact funext fun i => (show ∀ a b : Bool, (a ^^ (b ^^ a)) = b by decide) (a i) (b i)
    · rintro rfl
      exact funext fun i => (show ∀ a t : Bool, ((a ^^ t) ^^ a) = t by decide) (a i) (t i)
  have assoc (a b t : Vec m) : plus (plus a b) t = plus a (plus b t) :=
    funext fun i => Bool.xor_assoc (a i) (b i) (t i)
  have reader (a b t : Vec k) : plus (plus a b) t = plus a (plus b t) :=
    funext fun i => Bool.xor_assoc (a i) (b i) (t i)
  constructor
  · intro ok
    obtain ⟨three, shift⟩ := Bool.and_eq_true_iff.mp ok
    obtain ⟨two, view⟩ := Bool.and_eq_true_iff.mp three
    obtain ⟨one, bits⟩ := Bool.and_eq_true_iff.mp two
    obtain ⟨live, rows⟩ := Bool.and_eq_true_iff.mp one
    have ea := (checkedRows _ _).mp rows
    have ef := (checkedRows _ _).mp view
    refine ⟨equal live, ?_, ?_⟩
    · intro u
      rw [translate, mul_plus, assoc, (rhs _ _ _).mp (equal bits), ← mul_compose, ea,
          mul_compose, mul_plus]
    · intro u
      rw [translate, System.output, System.output, mul_plus, reader, equal shift, ← mul_compose, ef]
  · rintro ⟨live, mapping, reading⟩
    have a := split (a := compose old.a d) (b := compose c now.a)
      (u := plus (mul old.a z) old.b) (v := mul c now.b) (by
        intro v
        simpa only [translate, mul_plus, assoc, mul_compose] using mapping v)
    have b := split (a := compose old.f d) (b := now.f)
      (u := plus (mul old.f z) old.offset) (v := now.offset) (by
        intro v
        simpa only [translate, System.output, mul_plus, reader, mul_compose] using reading v)
    unfold checkMap
    simp only [Bool.and_eq_true_iff]
    exact ⟨⟨⟨⟨equalVec live, (checkedRows _ _).mpr a.1⟩, equalVec ((rhs _ _ _).mpr a.2)⟩,
      (checkedRows _ _).mpr b.1⟩, equalVec b.2⟩

private theorem liveAt (old : System m n k) (now : System p q k) (c : Matrix m p)
    (d : Matrix n q) (z : Vec n) (w : Vec q) (ok : checkMap old now d c z w = true)
    (u : Vec q) (hu : now.feasible u) :
    old.feasible (translate d z u) ∧ old.output (translate d z u) = now.output u := by
  obtain ⟨_, eq, out⟩ := (equations old now c d z w).mp ok
  have h := eq u
  rw [show mul now.a u = now.b from hu, xor_self, atZero] at h
  exact ⟨plus_cancel (h.trans (xor_self _).symm), out u⟩

private theorem respects (xs : Fin r → Vec q) (d : Matrix n q) (z : Vec n)
    (t : Vec r) (eq : mul (augmented xs) t = zero) :
    mul (columns fun j => translate d z (xs j)) t = zero := by
  rw [translateColumns, mul_compose, eq, atZero]

private theorem kills (a : Matrix m n) (delta : Fin r → Vec n)
    (h : ∀ j, mul a (delta j) = zero) (t : Vec r) : mul a (mul (columns delta) t) = zero := by
  have gone : compose a (columns delta) = fun _ => zero := by
    funext i j
    exact congrFun (h j) i
  rw [← mul_compose, gone]
  exact funext fun _ => dot_zero _

private theorem interpolate (u : Matrix q r) (v : Matrix n r)
    (respectsKernel : ∀ t, mul u t = zero → mul v t = zero) :
    ∃ g : Matrix r q, compose (compose v g) u = v := by
  obtain ⟨g, sectionEq⟩ := sectionOnRange u
  refine ⟨g, matrix_ext fun t => ?_⟩
  have h := respectsKernel (plus (mul g (mul u t)) t) (by rw [mul_plus, sectionEq, xor_self])
  rw [mul_plus] at h
  rw [mul_compose, mul_compose]
  exact plus_cancel (h.trans (xor_self _).symm)

/-- Given one valid substitution and feasible current samples, prescribe
    their earlier images simultaneously. The equation map and the current
    witness are held fixed. The extra condition preserves every affine
    dependency, including repeated inputs and empty lists. -/
theorem simultaneous (old : System m n k) (now : System p q k)
    (c : Matrix m p) (d : Matrix n q) (z : Vec n) (w : Vec q)
    (ok : checkMap old now d c z w = true)
    (xs : Fin r → Vec q) (ys : Fin r → Vec n) (live : ∀ j, now.feasible (xs j)) :
    (∃ d' z', checkMap old now d' c z' w = true ∧ ∀ j, translate d' z' (xs j) = ys j) ↔
    (∀ j, old.feasible (ys j) ∧ old.output (ys j) = now.output (xs j)) ∧
      (∀ t, mul (augmented xs) t = zero → mul (columns ys) t = zero) := by
  constructor
  · rintro ⟨next, shift, valid, hits⟩
    constructor
    · intro j
      rw [← hits]
      exact liveAt old now c next shift w valid _ (live j)
    · intro t ht
      rw [show ys = fun j => translate next shift (xs j) from (funext hits).symm]
      exact respects xs next shift t ht
  · rintro ⟨perPoint, compatible⟩
    let mapped := fun j => translate d z (xs j)
    let delta := fun j => plus (ys j) (mapped j)
    have prior (j) := liveAt old now c d z w ok (xs j) (live j)
    have eqA (j) : mul old.a (delta j) = zero := by
      have h : mul old.a (mapped j) = old.b := (prior j).1
      rw [show delta j = plus (ys j) (mapped j) from rfl, mul_plus, h,
          show mul old.a (ys j) = old.b from (perPoint j).1, xor_self]
    have eqF (j) : mul old.f (delta j) = zero := by
      have h : mul old.f (ys j) = mul old.f (mapped j) :=
        plus_cancel ((perPoint j).2.trans (prior j).2.symm)
      rw [show delta j = plus (ys j) (mapped j) from rfl, mul_plus, h, xor_self]
    have rel (t) (ht : mul (augmented xs) t = zero) : mul (columns delta) t = zero := by
      have yh := compatible t ht
      have dh := respects xs d z t ht
      funext i
      change dot (plus (columns ys i) (columns mapped i)) t = _
      rw [dot_plus]
      change ((mul (columns ys) t i) ^^ (mul (columns mapped) t i)) = _
      rw [yh, show mul (columns mapped) t = zero from dh]
      rfl
    obtain ⟨g,hg⟩ := interpolate _ _ rel
    let h := compose (columns delta) g
    let next : Matrix n q := fun i => plus (d i) (fun j => h i j.succ)
    let shift := plus z (fun i => h i 0)
    have adjust (u) : translate next shift u =
        plus (translate d z u) (mul h (prepend true u)) := by
      rw [translate, translate, unroll, rearrange]
      exact congrArg (fun t => plus t shift) (funext fun i => dot_plus (d i) (fun j => h i j.succ) u)
    refine ⟨next, shift, (equations old now c _ _ _).mpr ?_, ?_⟩
    · obtain ⟨feasible, a, f⟩ := (equations old now c d z w).mp ok
      refine ⟨feasible, ?_, ?_⟩
      · intro u
        rw [adjust, mul_plus, show h = compose (columns delta) g from rfl, mul_compose, kills old.a delta eqA, plus_zero, a]
      · intro u
        rw [adjust, System.output, mul_plus, show h = compose (columns delta) g from rfl, mul_compose,
            kills old.f delta eqF, plus_zero]
        exact f u
    · intro j
      have onSample : mul h (prepend true (xs j)) = delta j :=
        funext fun i => congrFun (congrFun hg i) j
      rw [adjust, onSample]
      exact funext fun i =>
        (show ∀ a b : Bool, (a ^^ (b ^^ a)) = b by decide) (mapped j i) (ys j i)

end Entalith.Binary.Change.History
