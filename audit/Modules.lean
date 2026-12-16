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
  private entries : List (String × List (Published α))

variable {α : Type}

def ModuleTable.empty : ModuleTable α := ⟨[]⟩

inductive Missing where
  | provider
  | label
  deriving BEq

private def ModuleTable.get (table : ModuleTable α) (provider : String) :=
  (table.entries.find? (fun p => decide (p.1 = provider))).map Prod.snd

/-- Only prior, publicly named steps are addressable. A module which did
    not pass has an entry but cannot supply evidence, even for its prefix. -/
def ModuleTable.resolve (t : ModuleTable α) (provider label : String) :
    Except Missing (Published α) :=
  match t.get provider with
  | none => .error .provider
  | some facts =>
    match facts.find? (fun f => decide (f.label = label)) with
    | none => .error .label
    | some fact => .ok fact

/-- Check the entire export list before extending the table. The duplicate
    check covers names already visited, independently of the proof labels. -/
private def prepare (provider : String) (checked : CheckedModule) (seen : List String) :
    List (String × α) → Except String (List (Published α))
  | [] => .ok []
  | (label, data) :: rest =>
    if seen.any (fun key => decide (key = label)) then
      .error s!"duplicate export {provider}.{label}"
    else
      match checked.find? label with
      | none => .error s!"missing checked proof for {provider}.{label}"
      | some step =>
        match prepare provider checked (label :: seen) rest with
        | .error message => .error message
        | .ok facts => .ok (⟨label, data, step⟩ :: facts)

def ModuleTable.add (t : ModuleTable α) (provider : String)
    (accepted : Option CheckedModule) (offers : Array (String × α)) :
    Except String (ModuleTable α × Array (Published α)) :=
  if (t.get provider).isSome then .error s!"duplicate module {provider}"
  else
    match accepted with
    | none => .ok (⟨(provider, []) :: t.entries⟩, #[])
    | some checked =>
      match prepare provider checked [] offers.toList with
      | .error message => .error message
      | .ok facts => .ok (⟨(provider, facts) :: t.entries⟩, facts.toArray)


private theorem prepared {provider : String} {checked : CheckedModule} {seen : List String}
    {offers : List (String × α)} {facts : List (Published α)}
    (h : prepare provider checked seen offers = .ok facts) :
    facts.map (fun f => (f.label, f.data)) = offers ∧
    (facts.map Published.label).Nodup ∧
    ∀ f ∈ facts, checked.find? f.label = some f.proof ∧ f.label ∉ seen := by
  induction offers generalizing seen facts with
  | nil =>
    simp only [prepare, Except.ok.injEq] at h
    subst facts
    simp
  | cons item tail ih =>
    obtain ⟨label, data⟩ := item
    simp only [prepare] at h
    split at h
    · contradiction
    next fresh =>
      split at h
      · contradiction
      next step proof =>
        split at h
        · contradiction
        next rest success =>
          cases h
          obtain ⟨all, unique, sound⟩ := ih success
          refine ⟨by rw [List.map_cons, all], ?_, ?_⟩
          · rw [List.map_cons, List.nodup_cons]
            refine ⟨?_, unique⟩
            intro same
            obtain ⟨f, mem, eq⟩ := List.mem_map.mp same
            exact (sound f mem).2 (List.mem_cons.mpr (.inl eq))
          · intro f mem
            rcases List.mem_cons.mp mem with rfl | later
            · exact ⟨proof, fun prior => fresh (List.any_eq_true.mpr
                ⟨label, prior, decide_eq_true rfl⟩)⟩
            · exact ⟨(sound f later).1, fun prior =>
                (sound f later).2 (List.mem_cons.mpr (.inr prior))⟩

private theorem byName {facts : List (Published α)}
    (nodup : (facts.map Published.label).Nodup) (key : String) (fact : Published α) :
    facts.find? (fun f => decide (f.label = key)) = some fact ↔
      fact ∈ facts ∧ fact.label = key := by
  constructor
  · intro found
    have eq := List.find?_some found
    exact ⟨List.mem_of_find?_eq_some found, of_decide_eq_true eq⟩
  · rintro ⟨mem, rfl⟩
    induction facts with
    | nil => contradiction
    | cons first rest ih =>
      rw [List.map_cons, List.nodup_cons] at nodup
      rw [List.find?_cons]
      rcases List.mem_cons.mp mem with rfl | later
      · simp
      · have different : first.label ≠ fact.label :=
          fun eq => nodup.1 (List.mem_map.mpr ⟨fact, later, eq.symm⟩)
        simp [different, ih nodup.2 later]

/-- Publication preserves prior resolutions. Refusal makes no label
    available. Acceptance publishes precisely the declared facts in order,
    each with the step checked under that name. -/
theorem ModuleTable.atomic {before afterTable : ModuleTable α} {name : String}
    {accepted : Option CheckedModule} {offers : Array (String × α)} {exports : Array (Published α)}
    (success : before.add name accepted offers = .ok (afterTable, exports)) :
    (∀ key, before.resolve name key = .error .provider) ∧
    (∀ other key, other ≠ name → afterTable.resolve other key = before.resolve other key) ∧
    match accepted with
    | none => exports = #[] ∧ ∀ key, afterTable.resolve name key = .error .label
    | some checked =>
      exports.toList.map (fun f => (f.label, f.data)) = offers.toList ∧
      (∀ f ∈ exports.toList, checked.find? f.label = some f.proof) ∧
      (∀ key fact, afterTable.resolve name key = .ok fact ↔
        fact ∈ exports.toList ∧ fact.label = key) := by
  unfold add at success
  cases previous : before.get name with
  | some _ => simp [previous] at success
  | none =>
    simp only [previous, Option.isSome_none, Bool.false_eq_true, ite_false] at success
    refine ⟨fun key => by simp [resolve, previous], ?_⟩
    cases accepted with
    | none =>
      cases success
      exact ⟨fun other key different => by simp [resolve, get, Ne.symm different],
        rfl, fun key => by simp [resolve, get]⟩
    | some checked =>
      simp only at success
      split at success
      · contradiction
      next facts ok =>
        cases success
        obtain ⟨all, nodup, origin⟩ := prepared ok
        simp only
        refine ⟨fun other key different => by simp [resolve, get, Ne.symm different],
          all, fun f mem => (origin f mem).1, ?_⟩
        intro key fact
        rw [← byName nodup]
        simp [resolve, get]
        cases facts.find? (fun f => decide (f.label = key)) <;> simp

end Entalith.Audit
