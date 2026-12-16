import language.Syntax
import audit.Modules
import Lean.Elab.Deriving.FromToJson

namespace Entalith.Language
open Lean Audit

structure Offer (α : Type) where
  label : String
  recipe : α
  deriving FromJson, ToJson

/-- A source line alone cannot explain which import failed. Local errors
    can occupy the same span as a valid borrow. -/
structure LinkIssue where
  issue : Diagnostic
  blocked : Option String := none

abbrev Linking := Except LinkIssue

def localCheck {α : Type} (check : Checked α) : Linking α :=
  check.mapError fun issue => {issue}

namespace Project

structure Edge where
  label : String
  provider : String
  exported : String
  subject : String
  deriving ToJson

def record {α : Type} (describe : α → Option Json) (f : Published α) : Json :=
  let fields := [("label", toJson f.label), ("theorem", toJson f.proof.name.toString)]
  match describe f.data with
  | some recipe => Json.mkObj (("recipe", recipe) :: fields)
  | none => Json.mkObj fields

/-- A profile without a proposal language admits only an empty list of hints. -/
inductive NoProposal

instance : FromJson NoProposal where
  fromJson? _ := .error "this profile takes no proposals"

instance : ToJson NoProposal where
  toJson := nofun

/-- Export data stays in the graph. Optional proposals have a separate
    input type and never supply checked steps. -/
structure Linked (α ρ : Type) where
  goal : Judgment
  assembly : Assembly
  annotate : Json → Json
  offers : Array (Offer α)
  recipes : Array (Offer ρ)
  reused : Array String

def edge? (l : Line) : Option Edge := do
  guard (l.form == "claim" && l.rule == "borrow")
  let [provider, exported, subject] := l.args | none
  return ⟨l.label, provider, exported, subject⟩

/-- A profile interprets the local subject. Only the shared checker can
    turn a prior step into an application at this exact judgment. -/
def borrow {α β : Type} (l : Line) (prior : ModuleTable α)
    (requirement : Edge → α → Linking (β × Judgment))
    (explain : Edge → α → β → String) : Linking (β × Application) := do
  let some edge := edge? l |
    localCheck (invalid l.source.span "expected claim name using borrow(Module, proof, subject);")
  let blocked := fun kind slot reason =>
    LinkIssue.mk ⟨kind, l.source.argumentSpan slot, reason⟩ (some l.label)
  let fact ← (prior.resolve edge.provider edge.exported).mapError fun
    | .provider => blocked .invalid 0 s!"borrow requires an earlier module {edge.provider}"
    | .label => blocked .denied 1 s!"missing checked export {edge.provider}.{edge.exported}"
  let (item, needed) ← requirement edge fact.data
  let some rule := fact.proof.useAt? needed |
    throw (blocked .denied 2 (explain edge fact.data item))
  return (item, rule)

end Project
end Entalith.Language
