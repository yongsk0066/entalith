import language.Affine
import audit.Assemble

/- This is the sole mapping from surface values to Lean expressions.
   The set of constructors and proof functions is fixed. No input string
   is elaborated, quoted as host code or turned into a constant name. -/
namespace Entalith.Language.Terms
open Lean Audit Observation

private def list (type : Name) (xs : List Expr) : Expr :=
  let α := mkConst type
  xs.foldr (fun x rest => mkApp3 (mkConst ``List.cons [.zero]) α x rest)
    (mkApp (mkConst ``List.nil [.zero]) α)

private def masks (xs : List Nat) := list ``Nat (xs.map mkRawNatLit)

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

private def reflTrue := mkApp2 (mkConst ``Eq.refl [.succ .zero]) (mkConst ``Bool) (mkConst ``Bool.true)

def output (width value : Nat) : String :=
  String.ofList ((List.range width).map fun i => if value.testBit i then '1' else '0')

def goal (g : Expectation) : Judgment :=
  let count := if g.branches.length == 1 then "1 branch" else s!"{g.branches.length} branches"
  let name := s!"Unique {output g.width g.answer} at {g.epoch} across {count}"
  ⟨name, mkApp (mkAppN (mkConst ``Observation.Contract) (parameters g))
    (list ``Branch (g.branches.map branch))⟩

private def raw (c : Certificate) : Judgment :=
  let s := c.subject.branch.source
  let value := output s.project.rows.length c.value
  ⟨s!"Raw {c.subject.name} = {value} at {s.epoch}",
   mkApp2 (mkConst ``Observation.Raw) (subject s) (mkRawNatLit c.value)⟩

private def aligned (g : Expectation) (a : Alternative) : Judgment :=
  ⟨s!"Aligned {a.name} = {output g.width g.answer} at {g.epoch}",
   mkApp (mkAppN (mkConst ``Observation.Aligned) (parameters g)) (branch a.branch)⟩

private def projection (c : Certificate) : Application :=
  let params := #[subject c.subject.branch.source, mkRawNatLit c.value, evidence c.witness]
  let check := mkAppN (mkConst ``Observation.accepts) params
  let failure := s!"certificate {c.name} fails the witness, row combination or output check"
  { name := ``Observation.certified
    premises := []
    conclusion := raw c
    cost := 5
    conditions := #[⟨c.block.header.span.line, failure, check⟩]
    build := fun _ => mkApp (mkAppN (mkConst ``Observation.certified) params) reflTrue }

def factor (g : Expectation) (c : Certificate) : Application :=
  if c.stage == .projection then projection c else
  let params := parameters g ++ #[branch c.subject.branch, evidence c.witness]
  let check := mkAppN (mkConst ``Observation.acceptsView) params
  let failure := s!"certificate {c.name} fails the observation check"
  { name := ``Observation.certifiedView
    premises := []
    conclusion := aligned g c.subject
    cost := 7
    conditions := #[⟨c.block.header.span.line, failure, check⟩]
    build := fun _ => mkApp (mkAppN (mkConst ``Observation.certifiedView) params) reflTrue }

def observe (g : Expectation) (c : Certificate) (line : Nat) : Application :=
  let b := c.subject.branch
  let params := parameters g ++ #[subject b.source, view b.view, mkRawNatLit c.value]
  let check := mkAppN (mkConst ``Observation.maps) params
  let failure := s!"{c.subject.name} does not map the certified value to {output g.width g.answer}"
  { name := ``Observation.observe
    premises := [("raw", raw c)]
    conclusion := aligned g c.subject
    cost := 9
    conditions := #[⟨line, failure, check⟩]
    build := fun args => mkApp2 (mkAppN (mkConst ``Observation.observe) params) args[0]! reflTrue }

/-- Expand a variadic join into applications of proved list constructors.
    Its premise types and the resulting contract share the very same list. -/
def agree (model : Model) : Application :=
  let g := model.target
  let ps := parameters g
  let bs := g.branches.map branch
  { name := ``Observation.agree
    premises := model.subjects.toList.map fun a => (a.name, aligned g a)
    conclusion := goal g
    cost := 10 + bs.length * 8
    build := fun args => Id.run do
      let mut rest := []
      let mut covered := mkAppN (mkConst ``Observation.nil) ps
      for (b, term) in (bs.zip args.toList).reverse do
        covered := mkApp4 (mkAppN (mkConst ``Observation.cons) ps) b (list ``Branch rest) term covered
        rest := b :: rest
      return mkApp3 (mkAppN (mkConst ``Observation.agree) ps) bs.head!
        (list ``Branch bs.tail) covered }

end Entalith.Language.Terms
