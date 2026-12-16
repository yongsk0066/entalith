import library.search.Machine

namespace Entalith.Search

variable {X : Type} {d : Space X} {l : Limit} {s : State X} {t : Ticket} {wrong : List Nat}

/-- Exactly the current region and the caller's screen, in input order. -/
def survivors (d : Space X) (s : State X) : List Nat :=
  ((s.work.queue.headD []).filter d.screen).map d.key

private theorem submitted (ids : List Nat) :
    step d l s (.submit t (.narrow ids)) =
      match s.control.send l (s.work.front d) (.finish t) with
      | .error why => .error (.refused why)
      | .ok control =>
        match s.work.settle d (.narrow ids) with
        | .error why => .error why
        | .ok work => .ok ⟨control, work⟩ := rfl

/-- After a retention error, exactly one ordered list can finish that same
    reservation. The proof also identifies the state used by every suffix. -/
theorem uniqueRetention
    (refused : step d l s (.submit t (.narrow wrong)) = .error .retention) :
    ∃ next, ∀ ids, step d l s (.submit t (.narrow ids)) =
      if survivors d s = ids then .ok next else .error .retention := by
  rw [submitted] at refused
  cases sent : s.control.send l (s.work.front d) (.finish t) with
  | error e => rw [sent] at refused; cases refused
  | ok c =>
    cases head : s.work.queue with
    | nil => simp only [sent, Frontier.settle, head] at refused; cases refused
    | cons xs more =>
      let part := Frontier.start (xs.filter d.screen)
      refine ⟨⟨c, part.queue ++ more, part.seen ++ s.work.seen⟩, ?_⟩
      intro ids
      simp only [submitted, sent, Frontier.settle, head, Frontier.replace, survivors,
        List.headD_cons]
      by_cases same : (xs.filter d.screen).map d.key = ids
      · rw [ite_eq_right (fun ne => ne same), ite_eq_left same]
      · rw [ite_eq_left same, ite_eq_right same]

private theorem finishedIssued {front : Option Nat} {a b : Ledger}
    (h : Ledger.Step l front a (some (.finish t)) b) : b.issued = a.issued := by
  cases h
  rfl

/-- The proposed event releases the same ticket, preserves the number of
    reservations issued, and leaves a sound frontier. Later events must
    still be replayed and the final decision still needs to be checked. -/
theorem repairRetention (sound : d.Sound) (prior : Invariant d l s)
    (refused : step d l s (.submit t (.narrow wrong)) = .error .retention) :
    ∃ next, step d l s (.submit t (.narrow (survivors d s))) = .ok next ∧
      s.control.lease = some t ∧ next.control.lease = none ∧
      (view l next.control).issued = (view l s.control).issued ∧ Invariant d l next := by
  obtain ⟨next, correct⟩ := uniqueRetention refused
  have ok := correct (survivors d s)
  rw [ite_eq_left rfl] at ok
  have result := simulation sound prior (.submit t (.narrow (survivors d s)))
  simp only [attempt, ok, Event.signal] at result
  obtain ⟨sent, inv⟩ := result
  obtain ⟨owned, released⟩ := sent.finished
  exact ⟨next, ok, owned, released, finishedIssued sent, inv⟩

end Entalith.Search
