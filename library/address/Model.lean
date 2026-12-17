/- One measured graph request. The row tag precedes permutation. Arc
   slots are numbered after permutation. Vertices are numbered by position.
   The alternative placement and group representatives are proof data. -/
namespace Entalith.Address

structure Point where
  x : Int
  y : Int

structure Occurrence where
  tag : Nat
  start : Nat
  finish : Nat
  jump : Point
  weight : Nat
  dual : Point

structure Cut where
  source : Nat
  slot : Nat
  left : Nat
  right : Nat
  price : Nat
  deriving DecidableEq

structure Axis where
  groups : List Nat
  arcs : List Cut
  mask : Nat

structure Request where
  revision : Nat
  build : Nat
  run : Nat
  anchor : Nat
  excess : Nat
  positions : List Point
  rows : List Occurrence
  x : Axis
  y : Axis
  both : Nat
  erasures : List Nat

structure Proof where
  reps : List Nat
  alternative : List Int

structure Query where
  vertex : Nat
  fixed : Bool

end Entalith.Address
