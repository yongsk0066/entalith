import encoding.Prefix

namespace Entalith.Octets

/-- Two interpretations of a binary grammar. `accepts` describes finite
    lists. `read` operates on packed streams with no list allocation.
    The law covers every positive suffix, including the end marker 1. -/
structure Grammar (α : Type) where
  accepts : α → List Nat → Prop
  read : Nat → Option (α × Nat)
  law : ∀ (src : Nat) (v : α) (r : Nat), 0 < r →
    (read src = some (v, r) ↔ ∃ xs, Bytes xs ∧ accepts v xs ∧ src = prepend xs r)

namespace Grammar

variable {α β : Type}

def parse (p : Grammar α) (src : Nat) : Option α := do
  let (v, rest) ← p.read src
  if rest = 1 then some v else none

theorem recognized (p : Grammar α) (src : Nat) (v : α) :
    p.parse src = some v ↔ ∃ xs, encode xs = some src ∧ p.accepts v xs := by
  have h : p.parse src = some v ↔ p.read src = some (v, 1) := by
    unfold parse
    cases p.read src with
    | none => simp
    | some x =>
      obtain ⟨a, b⟩ := x
      by_cases hb : b = 1 <;> simp [hb]
  rw [h, p.law _ _ _ Nat.zero_lt_one]
  constructor
  · rintro ⟨xs, ok, syntaxOk, rfl⟩
    exact ⟨xs, by unfold Bytes at ok; rw [packed, encode, ite_eq_left ok], syntaxOk⟩
  · rintro ⟨xs, enc, syntaxOk⟩
    unfold encode at enc
    split at enc
    · exact ⟨xs, by assumption, syntaxOk, by rw [packed]; exact (Option.some.inj enc).symm⟩
    · contradiction

theorem correspondence (p : Grammar α) {xs : List Nat} {src : Nat}
    (encoded : encode xs = some src) (v : α) :
    p.parse src = some v ↔ p.accepts v xs := by
  rw [recognized]
  constructor
  · rintro ⟨ys, enc, accepted⟩
    exact encode_injective enc encoded ▸ accepted
  · exact fun h => ⟨xs, encoded, h⟩

def yieldValue (a : α) : Grammar α where
  accepts v xs := a = v ∧ xs = []
  read src := some (a, src)
  law src v r _ := by
    constructor
    · intro h
      obtain ⟨rfl,rfl⟩ := Prod.mk.inj (Option.some.inj h)
      exact ⟨[], rfl, ⟨rfl,rfl⟩, rfl⟩
    · rintro ⟨_, _, ⟨rfl, rfl⟩, rfl⟩
      rfl

def reject : Grammar α where
  accepts _ _ := False
  read _ := none
  law _ _ _ _ := by simp

/-- Concatenation relates the two pieces through an existential intermediate
    value. The implementation reads deterministically from left to right. -/
def thenRead (p : Grammar α) (q : α → Grammar β) : Grammar β where
  accepts b xs := ∃ a left right, xs = left ++ right ∧
    p.accepts a left ∧ (q a).accepts b right
  read src := (p.read src).bind fun (a, mid) => (q a).read mid
  law src b r nz := by
    constructor
    · intro h
      obtain ⟨⟨a, mid⟩,hp,hq⟩ := Option.bind_eq_some_iff.mp h
      obtain ⟨ys, hy, hq', rfl⟩ := ((q a).law mid b r nz).mp hq
      obtain ⟨xs,hx,hp',rfl⟩ := (p.law _ a _ (prepend_pos ys nz)).mp hp
      exact ⟨xs ++ ys, by unfold Bytes; rw [List.all_append]; exact Bool.and_eq_true_iff.mpr ⟨hx,hy⟩,
        ⟨a,xs,ys,rfl,hp',hq'⟩, (prepend_append xs ys r).symm⟩
    · rintro ⟨_, good, ⟨a, xs, ys, rfl, hp, hq⟩, rfl⟩
      unfold Bytes at good
      rw [List.all_append] at good
      obtain ⟨hx, hy⟩ := Bool.and_eq_true_iff.mp good
      rw [prepend_append]
      exact Option.bind_eq_some_iff.mpr ⟨(a, prepend ys r),
        (p.law _ a _ (prepend_pos ys nz)).mpr ⟨xs,hx,hp,rfl⟩,
        ((q a).law _ b _ nz).mpr ⟨ys,hy,hq,rfl⟩⟩

instance : Pure Grammar := ⟨yieldValue⟩
instance : Bind Grammar := ⟨thenRead⟩

def byte : Grammar Nat where
  accepts b xs := xs = [b]
  read := octet
  law src b r nz := by
    constructor
    · intro h
      unfold octet at h
      split at h
      · obtain ⟨rfl, rfl⟩ := Prod.mk.inj (Option.some.inj h)
        refine ⟨[src % 256], by simp [Bytes, Nat.mod_lt _ (by decide : 0 < 256)], rfl, ?_⟩
        rw [prepend, prepend, Nat.shiftRight_eq_div_pow, Nat.mul_comm]
        exact (Nat.mod_add_div src 256).symm
      · contradiction
    · rintro ⟨xs, ok, rfl, rfl⟩
      exact octet_prepend (of_decide_eq_true (Bool.and_eq_true_iff.mp ok).1) nz

def literal (bs : List Nat) : Grammar Unit where
  accepts _ xs := xs = bs
  read src := (strip src bs).map fun r => ((), r)
  law src v r nz := by
    cases v
    suffices strip src bs = some r ↔ Bytes bs ∧ src = prepend bs r by
      simp [this]
      constructor
      · exact fun ⟨ok,e⟩ => ⟨bs,ok,rfl,e⟩
      · rintro ⟨_,ok,rfl,e⟩; exact ⟨ok,e⟩
    induction bs generalizing src with
    | nil => simp [strip, Bytes, prepend]
    | cons b bs ih =>
      rw [strip]
      constructor
      · intro h
        obtain ⟨⟨x,tail⟩,hread,ht⟩ := Option.bind_eq_some_iff.mp h
        change (if x == b then strip tail bs else none) = some r at ht
        split at ht
        · rename_i same
          have hxb := Nat.eq_of_beq_eq_true same
          subst x
          obtain ⟨ok, rfl⟩ := (ih tail).mp ht
          obtain ⟨_, g, rfl, e⟩ := (byte.law _ b _ (prepend_pos bs nz)).mp hread
          exact ⟨Bool.and_eq_true_iff.mpr ⟨(Bool.and_eq_true_iff.mp g).1, ok⟩,e⟩
        · contradiction
      · rintro ⟨ok,rfl⟩
        obtain ⟨hb,hbs⟩ := Bool.and_eq_true_iff.mp ok
        rw [prepend, octet_prepend (of_decide_eq_true hb) (prepend_pos bs nz)]
        change (if b == b then strip (prepend bs r) bs else none) = some r
        rw [ite_eq_left (show (b == b) = true from Nat.beq_refl b)]
        exact (ih _).mpr ⟨hbs,rfl⟩

/-- The framed part consumes exactly its declared length. Matching a
    suffix at any other position is impossible, even for repeated zeros. -/
def lengthIs (n : Nat) (p : Grammar α) : Grammar α where
  accepts v xs := p.accepts v xs ∧ xs.length = n
  read src := do
    let (v, r) ← p.read src
    if drop src n = r then some (v,r) else none
  law src v r nz := by
    constructor
    · intro h
      obtain ⟨⟨a,k⟩,hread,hsize⟩ := Option.bind_eq_some_iff.mp h
      change (if drop src n = k then some (a,k) else none) = some (v,r) at hsize
      split at hsize
      · rename_i len
        obtain ⟨rfl,rfl⟩ := Prod.mk.inj (Option.some.inj hsize)
        obtain ⟨xs,ok,hs,rfl⟩ := (p.law _ _ _ nz).mp hread
        exact ⟨xs,ok,⟨hs, sameOffset ((drop_prepend ok _).trans len.symm)
          (by rw [drop_prepend ok]; exact Nat.ne_of_gt nz)⟩,rfl⟩
      · contradiction
    · rintro ⟨xs,ok,⟨hs,rfl⟩,rfl⟩
      exact Option.bind_eq_some_iff.mpr
        ⟨(v,r),(p.law _ _ _ nz).mpr ⟨xs,ok,hs,rfl⟩, by simp [drop_prepend ok]⟩

def payload (n : Nat) : Grammar Nat where
  accepts v xs := xs.length = n ∧ v = pack xs
  read src := if drop src n = 0 then none else some (takePacked src n, drop src n)
  law src v r nz := by
    constructor
    · intro h
      split at h
      · contradiction
      · obtain ⟨rfl, rfl⟩ := Prod.mk.inj (Option.some.inj h)
        obtain ⟨xs,ok,len,eq⟩ := split_prefix src n nz
        refine ⟨xs,ok,⟨len,?_⟩,eq⟩
        calc
          _ = takePacked (prepend xs (drop src n)) n := congrArg (takePacked · n) eq
          _ = pack xs := by rw [← len, take_prepend ok]
    · rintro ⟨xs,ok,⟨rfl,rfl⟩,rfl⟩
      rw [drop_prepend ok, ite_eq_right (Nat.ne_of_gt nz), take_prepend ok]

/-- A document may inspect the end marker. A prefix grammar cannot do
    this, because its law must hold for *every* nonempty suffix. -/
structure Document (α : Type) where
  accepts : α → List Nat → Prop
  parse : Nat → Option α
  recognized : ∀ src a, parse src = some a ↔
    ∃ xs, encode xs = some src ∧ accepts a xs

/-- An optional final production. Absence requires end of input. Once
    a single byte remains, a failed or partial trailer cannot be ignored. -/
def withTrailer (start : Grammar α) (absent : α → β) (tail : α → Grammar β)
    (nonempty : ∀ a, (tail a).parse 1 = none) : Document β where
  accepts b xs := (∃ a, start.accepts a xs ∧ absent a = b) ∨
    (thenRead start tail).accepts b xs
  parse src := do
    let (a, r) ← start.read src
    if r = 1 then some (absent a) else (tail a).parse r
  recognized src b := by
    have split :
        (do let (a, r) ← start.read src
            if r = 1 then some (absent a) else (tail a).parse r) = some b ↔
        (∃ a, start.parse src = some a ∧ absent a = b) ∨
          (thenRead start tail).parse src = some b := by
      cases h : start.read src with
      | none => simp [parse, thenRead, h]
      | some pair =>
        obtain ⟨a, r⟩ := pair
        by_cases endOfInput : r = 1
        · subst r
          have empty := nonempty a
          unfold parse at empty
          simp [parse, thenRead, h, empty]
        · simp [parse, thenRead, h, endOfInput]
    rw [split, recognized]
    constructor
    · rintro (⟨a, ok, eq⟩ | ⟨xs, enc, ok⟩)
      · obtain ⟨xs, enc, h⟩ := (start.recognized src a).mp ok
        exact ⟨xs, enc, .inl ⟨a, h, eq⟩⟩
      · exact ⟨xs, enc, .inr ok⟩
    · rintro ⟨xs, enc, (⟨a, h, eq⟩ | ok)⟩
      · exact .inl ⟨a, (start.recognized src a).mpr ⟨xs, enc, h⟩, eq⟩
      · exact .inr ⟨xs, enc, ok⟩

end Grammar
end Entalith.Octets
