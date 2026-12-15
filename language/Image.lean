import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Language
open Lean

/-- Only the driver supplies the bytes, after matching a separately
    selected digest. The frontend constructs a marked integer from them. -/
structure ImageInput (α : Type) where
  target : α
  image : List Nat
  deriving FromJson, ToJson

def ascii (s : String) := s.toList.map Char.toNat

end Entalith.Language
