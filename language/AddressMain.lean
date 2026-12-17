import language.Address

open Entalith.Language

def main : List String → IO Unit :=
  Project.run ⟨`adapters.qristal.Address, Addr.head,
    fun w => some (Lean.toJson w), Addr.read, Addr.link⟩
