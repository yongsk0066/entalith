import audit.Replay

/- An ordered symbol table for checked evidence. Profiles supply the meaning
   of each export and construct the judgment requested by a consumer. -/
namespace Entalith.Audit

structure Published (α : Type) where
  private mk ::
  label : String
  data : α
  proof : CheckedStep

structure ModuleTable (α : Type) where
  private mk ::
  private entries : List (String × Array (Published α))

variable {α : Type}

def ModuleTable.empty : ModuleTable α := ⟨[]⟩

inductive Missing where
  | provider
  | label
  deriving BEq

/-- Only prior, publicly named steps are addressable. A module which did
    not pass has an entry but cannot supply evidence, even for its prefix. -/
def ModuleTable.resolve (t : ModuleTable α) (provider label : String) :
    Except Missing (Published α) := do
  let some exports := t.entries.lookup provider | throw .provider
  let some found := exports.find? (·.label == label) | throw .label
  return found

/-- Extend atomically in source order. Metadata, such as a suggested
    witness, cannot stand in for an accepted proof with that name. -/
def ModuleTable.add (t : ModuleTable α) (provider : String)
    (accepted : Option CheckedModule) (offers : Array (String × α)) :
    Except String (ModuleTable α × Array (Published α)) := do
  if (t.entries.lookup provider).isSome then
    throw s!"duplicate module {provider}"
  let mut exports : Array (Published α) := #[]
  if let some checked := accepted then
    for (label, data) in offers do
      if exports.any (·.label == label) then
        throw s!"duplicate export {provider}.{label}"
      let some proof := checked.find? label |
        throw s!"missing checked proof for {provider}.{label}"
      exports := exports.push ⟨label, data, proof⟩
  return (⟨(provider, exports) :: t.entries⟩, exports)

end Entalith.Audit
