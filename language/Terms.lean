import language.Affine
import audit.Assemble

/- The Terms namespace maps surface values to Lean expressions.
   The set of constructors and proof functions is fixed. No input string
   is elaborated, quoted as host code or turned into a constant name. -/
namespace Entalith.Language.Terms
open Lean Audit Observation

def list (type : Name) (xs : List Expr) : Expr :=
  let α := mkConst type
  xs.foldr (fun x rest => mkApp3 (mkConst ``List.cons [.zero]) α x rest)
    (mkApp (mkConst ``List.nil [.zero]) α)

def masks (xs : List Nat) := list ``Nat (xs.map mkRawNatLit)

private def view (p : Observation.Map) : Expr :=
  mkApp2 (mkConst ``Observation.Map.mk) (masks p.rows) (mkRawNatLit p.offset)

private def subject (s : Observation.Source) : Expr :=
  mkApp6 (mkConst ``Observation.Source.mk) (mkRawNatLit s.epoch) (mkRawNatLit s.branch)
    (mkRawNatLit s.inputs) (masks s.equations) (mkRawNatLit s.rhs) (view s.project)

private def branch (b : Branch) : Expr :=
  mkApp2 (mkConst ``Branch.mk) (subject b.source) (view b.view)

private def evidence (w : Witness) : Expr :=
  mkApp4 (mkConst ``Witness.mk) (mkRawNatLit w.epoch) (mkRawNatLit w.branch)
    (mkRawNatLit w.input) (masks w.mix)

private def parameters (g : Expectation) : Array Expr :=
  #[mkRawNatLit g.epoch, mkRawNatLit g.width, mkRawNatLit g.answer]

def reflTrue := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) (mkConst ``Bool.true)

def output (width value : Nat) : String :=
  String.ofList ((List.range width).map fun i => if value.testBit i then '1' else '0')

def observationContract := ``Observation.Contract

def goal (g : Expectation) : Judgment :=
  let count := if g.branches.length == 1 then "1 branch" else s!"{g.branches.length} branches"
  let name := s!"Unique {output g.width g.answer} at {g.epoch} across {count}"
  ⟨name, mkApp (mkAppN (mkConst observationContract) (parameters g))
    (list ``Branch (g.branches.map branch))⟩

private def projectionType (name : String) (s : Observation.Source) (value : Nat) : Judgment :=
  let word := output s.project.rows.length value
  ⟨s!"Raw {name} = {word} at {s.epoch}",
   mkApp2 (mkConst ``Observation.Raw) (subject s) (mkRawNatLit value)⟩

def raw (c : Certificate) (value : Nat) : Judgment :=
  projectionType c.subject.name c.subject.branch.source value

private def aligned (g : Expectation) (a : Alternative) : Judgment :=
  ⟨s!"Aligned {a.name} = {output g.width g.answer} at {g.epoch}",
   mkApp (mkAppN (mkConst ``Observation.Aligned) (parameters g)) (branch a.branch)⟩

private def vacant (g : Expectation) (a : Alternative) : Judgment :=
  ⟨s!"Vacant {a.name} at {g.epoch}",
   mkApp3 (mkConst ``Observation.Vacant) (mkRawNatLit g.epoch)
     (mkRawNatLit g.width) (branch a.branch)⟩

/-- All primitive certificate forms instantiate a fixed theorem whose
    last argument is a checked equality to true. -/
private def checked (line : Nat) (rule test : Name) (params : Array Expr)
    (result : Judgment) (failure : String) : Application :=
  { name := rule
    premises := []
    conclusion := result
    cost := params.size + 2
    conditions := #[⟨line, failure, mkAppN (mkConst test) params, .denied⟩]
    build := fun _ => mkApp (mkAppN (mkConst rule) params) reflTrue }

def projection (line : Nat) (label name : String) (s : Observation.Source)
    (value : Nat) (w : Witness) : Application :=
  checked line ``Observation.certified ``Observation.accepts
    #[subject s, mkRawNatLit value, evidence w] (projectionType name s value)
    s!"certificate {label} fails the witness, row combination or output check"

def claim (g : Expectation) (c : Certificate) : Application :=
  let b := c.subject.branch
  match c.evidence with
  | .projection value w =>
    projection c.block.header.span.line c.name c.subject.name b.source value w
  | .observation _ w =>
    checked c.block.header.span.line ``Observation.certifiedView ``Observation.acceptsView
      (parameters g ++ #[branch b, evidence w]) (aligned g c.subject)
      s!"certificate {c.name} fails the observation check"
  | .contradiction epoch rows =>
    checked c.block.header.span.line ``Observation.refuted ``Observation.refutes
      #[mkRawNatLit g.epoch, mkRawNatLit g.width, branch b, mkRawNatLit epoch, mkRawNatLit rows]
      (vacant g c.subject) s!"certificate {c.name} fails the contradiction check"

def observe (g : Expectation) (c : Certificate) (value line : Nat) : Application :=
  let b := c.subject.branch
  let params := parameters g ++ #[subject b.source, view b.view, mkRawNatLit value]
  let check := mkAppN (mkConst ``Observation.maps) params
  let failure := s!"{c.subject.name} does not map the certified value to {output g.width g.answer}"
  { name := ``Observation.observe
    premises := [("raw", raw c value)]
    conclusion := aligned g c.subject
    cost := 9
    conditions := #[⟨line, failure, check, .denied⟩]
    build := fun args => mkApp2 (mkAppN (mkConst ``Observation.observe) params) args[0]! reflTrue }

/-- Each slot must prove agreement with a sample or prove impossibility
    on the exact branch. The proof index tracks existence over the suffix.
    No rearrangement, deletion or unchecked sentinel value is involved. -/
def agree (model : Model) (line : Nat) : Result Application := do
  let g := model.target
  let ps := parameters g
  let slots := model.subjects.toList.map fun a =>
    let empty := model.certificates.any fun c => c.subject.name == a.name && c.vacant
    (a, empty)
  if slots.all (·.2) then
    throw ⟨.denied, line, "agree needs a feasible branch, all certificates claim contradiction"⟩
  let bs := g.branches.map branch
  return {
    name := ``Observation.agree
    premises := slots.map fun (a, empty) => (a.name, if empty then vacant g a else aligned g a)
    conclusion := goal g
    cost := 10 + bs.length * 9
    build := fun args => Id.run do
      let mut rest := []
      let mut covered := mkAppN (mkConst ``Observation.nil) ps
      let mut live := false
      for ((b, (_, empty)), term) in ((bs.zip slots).zip args.toList).reverse do
        let rule := if empty then ``Observation.consVacant else ``Observation.cons
        covered := mkApp5 (mkAppN (mkConst rule) ps) b (list ``Branch rest)
          (mkConst (if live then ``Bool.true else ``Bool.false)) term covered
        live := live || !empty
        rest := b :: rest
      return mkApp3 (mkAppN (mkConst ``Observation.agree) ps) bs.head!
        (list ``Branch bs.tail) covered }

end Entalith.Language.Terms
