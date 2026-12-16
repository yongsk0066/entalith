import language.Codebook

open Entalith.Language

def main : List String → IO Unit :=
  Project.run ⟨`library.codebook.Contract, ``Entalith.Codebook.Contract,
    fun _ => none, Book.read, Book.link⟩
