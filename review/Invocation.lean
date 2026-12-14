import library.wasm.Contract
import review.Product
import review.AccumulatorImage

namespace FieldABI
open Entalith Wasm

def cell : Nat := 1049344

def PageSized (m : Memory) : Prop :=
  ∃ pages : Nat, pages ≤ 65536 ∧ m.size = pages * 65536

def Intact (m : Memory) : Prop :=
  Layout.intact (Product.tables Product.segment) m.data

def Ready (m : Memory) : Prop := Layout.endAddress ≤ m.size ∧ Intact m ∧ PageSized m

/-- A host may leave the old prefix in place, write outside the table,
    or re-establish the table after editing it. The latter requires actual
    evidence about the next memory, not evidence from the previous call. -/
inductive Host : Memory → Memory → Prop where
  | extend {m next : Memory} (prefixKept : next.Extends m) (pages : PageSized next) :
      Host m next
  | write {m : Memory} (i : Nat) (v : Byte) (bound : i < m.size)
      (apart : i < Layout.expBase ∨ cell ≤ i) : Host m (m.put i v)
  | recheck {m next : Memory} (sameSize : m.size = next.size) (table : Intact next) :
      Host m next
  | seq {m mid next : Memory} (first : Host m mid) (second : Host mid next) :
      Host m next

def value (x y : Word) := Polynomial.remainder 0x11D (x.val % 256) (y.val % 256)

def start (mod : Module) (m : Memory) : Prop :=
  Product.LayoutOK mod ∧ m.data cell = 0

end FieldABI

namespace Product
open Entalith Wasm

def api : Interface where
  name := [112,114,111,100,117,99,116]
  layout := FieldABI.start
  ready := FieldABI.Ready
  post m x y v next := v.val = FieldABI.value x y ∧ next = m

def Repeated : Prop := api.Contract image FieldABI.Host

end Product

namespace Accumulator
open Entalith Wasm FieldABI

/-- The result is a full i32. Exactly one memory byte is overwritten. -/
def api : Interface where
  name := [97,99,99,117,109,117,108,97,116,101]
  layout := start
  ready := Ready
  post m x y v next :=
    v.val = ((m.data cell).val ^^^ value x y) ∧ next = m.put cell (narrow v)

def Repeated : Prop := api.Contract image Host

end Accumulator
