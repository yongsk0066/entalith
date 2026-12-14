import encoding.Octets

namespace Entalith.Wasm

abbrev Byte := Fin 256
abbrev Word := Fin (2^32)

def narrow (w : Word) : Byte := ⟨w.val % 256, Nat.mod_lt _ (by decide)⟩
def widen (b : Byte) : Word := ⟨b.val, Nat.lt_trans b.isLt (by decide : 256 < 2^32)⟩

def band (x y : Word) : Word :=
  ⟨x.val &&& y.val, Nat.lt_of_le_of_lt Nat.and_le_left x.isLt⟩

def add (x y : Word) : Word :=
  ⟨(x.val + y.val) % (2^32), Nat.mod_lt _ (by decide)⟩

structure Memory where
  size : Nat
  data : Nat → Byte

/-- One active segment on otherwise zero-initialized pages. -/
def withSegment (pages base len bytes : Nat) : Memory :=
  ⟨pages * 65536, fun addr =>
    if base ≤ addr ∧ addr - base < len then Octets.atOffset bytes (addr - base) else 0⟩

def init (pages base len bytes : Nat) : Option Memory :=
  if pages ≤ 65536 && base + len ≤ pages * 65536 && Octets.sized bytes len then
    some (withSegment pages base len bytes)
  else none

/-- An extension may append arbitrary bytes, but cannot change the old prefix. -/
def Memory.Extends (next prior : Memory) : Prop :=
  prior.size ≤ next.size ∧ ∀ i, i < prior.size → next.data i = prior.data i

/-- Total functional update. An instruction must first prove its address in bounds. -/
def Memory.put (m : Memory) (addr : Nat) (b : Byte) : Memory :=
  {m with data := fun i => if i = addr then b else m.data i}

def bxor (x y : Word) : Word :=
  ⟨(x.val ^^^ y.val) % (2^32), Nat.mod_lt _ (by decide)⟩

inductive Local where
  | l0 | l1 | l2

inductive Op where
  | const (value : Word)
  | get (i : Local)
  | set (i : Local)
  | tee (i : Local)
  | band | add | bxor | eqz
  | load8 (offset : Word)
  | store8 (offset : Word)
  | brIf

/-- A sequence with one empty-typed block. Only the block may branch to depth 0.
    Restrict both block boundaries to an empty operand stack. -/
structure Code where
  setup : List Op
  body : List Op
  finish : List Op

def advance (inside : Bool) : Op → Nat → Option Nat
  | .get _, h | .const _, h => some (h+1)
  | .set _, h+1 => some h
  | .tee _, h+1 | .eqz, h+1 | .load8 _, h+1 => some (h+1)
  | .add, h+2 | .band, h+2 | .bxor, h+2 => some (h+1)
  | .store8 _, h+2 => some h
  | .brIf, 1 => if inside then some 0 else none
  | _, _ => none

def height (inside : Bool) : List Op → Nat → Option Nat
  | [], h => some h
  | op :: ops, h => (advance inside op h).bind (height inside ops)

def valid (c : Code) : Bool :=
  decide (height false c.setup 0 = some 0) && decide (height true c.body 0 = some 0) &&
  decide (height false c.finish 0 = some 1)

structure Frame where
  a : Word
  b : Word
  tmp : Word
  stack : List Word

def Frame.read (f : Frame) : Local → Word
  | .l0 => f.a
  | .l1 => f.b
  | .l2 => f.tmp

def Frame.write (f : Frame) (v : Word) : Local → Frame
  | .l0 => {f with a := v}
  | .l1 => {f with b := v}
  | .l2 => {f with tmp := v}

inductive Step where
  | next (f : Frame) (m : Memory)
  | jump (f : Frame)
  | trap
  | invalid

/-- The effective address uses unbounded addition, unlike i32.add.
    A memory trap aborts this instruction, retaining all earlier writes.
    `invalid` is a malformed instruction context, never a Wasm trap. -/
def step (m : Memory) (f : Frame) (op : Op) : Step :=
  match op, f.stack with
  | .const x, s => .next {f with stack := x :: s} m
  | .get i, s => .next {f with stack := f.read i :: s} m
  | .set i, v :: s => .next {f.write v i with stack := s} m
  | .tee i, v :: _ => .next (f.write v i) m
  | .band, y :: x :: s => .next {f with stack := band x y :: s} m
  | .add, y :: x :: s => .next {f with stack := add x y :: s} m
  | .bxor, y :: x :: s => .next {f with stack := bxor x y :: s} m
  | .eqz, x :: s => .next {f with stack := (if x.val = 0 then 1 else 0) :: s} m
  | .load8 off, x :: s =>
    let addr := off.val + x.val
    if addr < m.size then .next {f with stack := widen (m.data addr) :: s} m else .trap
  | .store8 off, v :: x :: s =>
    let addr := off.val + x.val
    if addr < m.size then .next {f with stack := s} (m.put addr (narrow v)) else .trap
  | .brIf, [x] =>
    if x.val = 0 then .next {f with stack := []} m else .jump {f with stack := []}
  | _, _ => .invalid

inductive Run where
  | done (fuel : Nat) (m : Memory) (f : Frame)
  | trap (m : Memory)
  | exhausted | invalid

/-- Each executed instruction costs one unit. A jump exits the single
    enclosing block. Setup and finish have no such label. -/
def run (inside : Bool) (m : Memory) : List Op → Nat → Frame → Run
  | [], fuel, f => .done fuel m f
  | _ :: _, 0, _ => .exhausted
  | op :: ops, fuel+1, f =>
    match step m f op with
    | .trap => .trap m
    | .jump g => if inside then .done fuel m g else .invalid
    | .next g next => run inside next ops fuel g
    | .invalid => .invalid

inductive Outcome where
  | returned (value : Word) (memory : Memory)
  | trap (memory : Memory)
  | exhausted | invalid

def finishCall (c : Code) (m : Memory) (fuel : Nat) (f : Frame) : Outcome :=
  match run false m c.finish fuel f with
  | .done _ after ⟨_, _, _, [x]⟩ => .returned x after
  | .exhausted => .exhausted
  | .trap after => .trap after
  | _ => .invalid

def enterBlock (c : Code) (m : Memory) (fuel : Nat) (f : Frame) : Outcome :=
  match run true m c.body fuel f with
  | .done left after g => finishCall c after left g
  | .exhausted => .exhausted
  | .trap after => .trap after
  | .invalid => .invalid

def invoke (c : Code) (m : Memory) (fuel : Nat) (x y : Word) : Outcome :=
  match run false m c.setup fuel ⟨x, y, 0, []⟩ with
  | .done left after f => enterBlock c after left f
  | .exhausted => .exhausted
  | .trap after => .trap after
  | .invalid => .invalid

end Entalith.Wasm
