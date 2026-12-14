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

inductive Local where
  | l0 | l1 | l2

inductive Op where
  | const (value : Word)
  | get (i : Local)
  | set (i : Local)
  | tee (i : Local)
  | band | add | eqz
  | load8 (offset : Word)
  | brIf

/-- A sequence with one empty-typed block. Only the block may branch to depth 0.
    Restrict both block boundaries to an empty operand stack. -/
structure Code where
  setup : List Op
  body : List Op
  finish : List Op

def height (inBlock : Bool) : List Op → Nat → Option Nat
  | [], h => some h
  | .get _ :: rest, h | .const _ :: rest, h => height inBlock rest (h+1)
  | .set _ :: rest, h+1 => height inBlock rest h
  | .tee _ :: rest, h+1 | .eqz :: rest, h+1 | .load8 _ :: rest, h+1 =>
    height inBlock rest (h+1)
  | .add :: rest, h+2 | .band :: rest, h+2 => height inBlock rest (h+1)
  | .brIf :: rest, 1 => if inBlock then height inBlock rest 0 else none
  | _, _ => none

def valid (c : Code) : Bool :=
  height false c.setup 0 == some 0 && height true c.body 0 == some 0 &&
  height false c.finish 0 == some 1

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
  | next (f : Frame)
  | jump (f : Frame)
  | trap

/-- The effective address uses unbounded addition, unlike i32.add. -/
def step (m : Memory) (f : Frame) (op : Op) : Step :=
  match op, f.stack with
  | .const x, s => .next {f with stack := x :: s}
  | .get i, s => .next {f with stack := f.read i :: s}
  | .set i, v :: s => .next {f.write v i with stack := s}
  | .tee i, v :: _ => .next (f.write v i)
  | .band, y :: x :: s => .next {f with stack := band x y :: s}
  | .add, y :: x :: s => .next {f with stack := add x y :: s}
  | .eqz, x :: s => .next {f with stack := (if x.val = 0 then 1 else 0) :: s}
  | .load8 off, x :: s =>
    let addr := off.val + x.val
    if addr < m.size then .next {f with stack := widen (m.data addr) :: s} else .trap
  | .brIf, x :: s =>
    if x.val = 0 then .next {f with stack := s} else .jump {f with stack := []}
  | _, _ => .trap

inductive Run where
  | done (fuel : Nat) (f : Frame)
  | jump (fuel : Nat) (f : Frame)
  | trap | exhausted

/-- Charge one unit per executed Op. Structural delimiters have no cost here. -/
def run (m : Memory) : List Op → Nat → Frame → Run
  | [], fuel, f => .done fuel f
  | _ :: _, 0, _ => .exhausted
  | op :: ops, fuel+1, f =>
    match step m f op with
    | .trap => .trap
    | .jump g => .jump fuel g
    | .next g => run m ops fuel g

inductive Outcome where
  | returned (value : Word) (memory : Memory)
  | trap | exhausted

def finishCall (c : Code) (m : Memory) (fuel : Nat) (f : Frame) : Outcome :=
  match run m c.finish fuel f with
  | .done _ ⟨_, _, _, [x]⟩ => .returned x m
  | .exhausted => .exhausted
  | _ => .trap

def invoke (c : Code) (m : Memory) (fuel : Nat) (x y : Word) : Outcome :=
  match run m c.setup fuel ⟨x, y, 0, []⟩ with
  | .done left f =>
    match run m c.body left f with
    | .done remaining g | .jump remaining g => finishCall c m remaining g
    | .exhausted => .exhausted
    | .trap => .trap
  | .exhausted => .exhausted
  | _ => .trap

end Entalith.Wasm
