import experiments.editor.Delivery

open Entalith.Delivery

#print axioms noRevival
#print axioms scope
#print axioms changed
#print axioms oneShot
#print axioms delivers

private def base : Context := ⟨"document", 1, 1, 1, "request", .verify, "bytes"⟩

private def action (s : Ledger) (code : Nat) : Event :=
  let c := s.active.getD base
  let t := Ticket.mk s.serial c
  match code with
  | 0 => .invalidate
  | 1 => .begin base
  | 2 => .begin {base with version := 2}
  | 3 => .begin {base with command := .check}
  | 4 => .begin {base with command := .audit}
  | 5 => .deliver t c .accepted
  | 6 => .deliver ⟨1, base⟩ base .accepted
  | 7 => .deliver t {c with inputs := "other"} .accepted
  | 8 => .deliver t c .audited
  | 9 => .deliver t c .typed
  | 10 => .deliver t c .rejected
  | _ => .deliver t {c with opened := 2} .accepted

private def code (s : Ledger) : Nat :=
  let context := match s.active with
    | none => 0
    | some c => match c.command with
      | .verify => c.version
      | .check => 3
      | .audit => 4
  let outcome := match s.shown.map (·.outcome) with
    | none => 0
    | some .accepted => 1
    | some .audited => 2
    | some .typed => 3
    | some .rejected => 4
    | _ => 5
  100 * s.serial + 10 * context + outcome

private def codes (s : Ledger) : Nat → List Nat
  | 0 => [code s]
  | n + 1 => code s :: (List.range 12).flatMap fun i => codes (step s (action s i)) n

def main : IO Unit := do
  IO.println (String.intercalate " " ((codes ⟨0, none, none⟩ 4).map toString))
