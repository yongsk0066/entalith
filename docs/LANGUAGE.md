# Language and compiler design

**Implemented in 0.0.5.** A plan in `.ent` selects and composes registered Lean theorems. A reviewer may specialize a theorem with typed arguments outside the plan. The [walkthrough](REPLAY.md) starts with an unfinished proof. The contract language below is proposed for 0.1. There is no installed `entalith` binary.

## Plan grammar

One record per line. This example uses a feasible world and the absence of any rival output.

```text
target reader17;
derive seen using feasible;
derive noOther using noRival;
derive answer using exclude(seen, noOther);
conclude answer;
```

```text
plan     = target step+ end
target   = "target" name ";"
step     = "derive" name "using" name [ "(" name { "," name } ")" ] ";"
end      = "conclude" name ";"
name     = [A-Za-z][A-Za-z0-9_]{0,63}
```

The [reader](../audit/Plan.lean) accepts ASCII, spaces, tabs, LF or CRLF, blank lines and whole-line comments beginning with `--` after indentation. Keywords and names are case sensitive. Use a unique step label for each derivation and refer only to earlier labels. Every step must reach the conclusion. Use the bare rule name for a leaf. Parentheses require at least one argument.

The reviewer selects the [challenge, rule aliases and optional bindings](../review/challenges.toml) outside the file. After [signature resolution](../audit/Resolve.lean), the [assembler](../audit/Assemble.lean) checks arguments in order against the resolved closed premise names, taken either directly from a closed theorem's type or from a [reviewed specialization](#reviewed-specializations). An equivalent alias requires a reviewed conversion. No imports, proof scripts, evaluation, substitutions, status records or user-supplied Lean expressions are accepted. A missing final argument or conclusion can leave a plan open. A reference to a nonexistent label is malformed.

Limits are 16,384 input bytes, 512 bytes per line before LF, 64 steps and 1,024 units per expanded term. Count one per rule and one per supplied data argument, with shared premises counted at each use. These bounds constrain the plan. They do not bound the cost of compiling a reviewed library or checking a theorem. The [exit codes](REPLAY.md#read-a-report) describe this prototype.

## Reviewed specializations

In [unique.ent](../examples/unique.ent), `derive result using certify(accepted);` uses the same [theorem](../library/Certificate.lean) as the [conflict](../examples/ambiguous.ent), [inconsistency](../examples/inconsistent.ent) and [net-flow](../examples/net.ent) plans. The `unique` registration supplies the following declarations in order.

| Parameter | Reviewed argument |
| --- | --- |
| Input type and witness type | `Affine.Subject`, `Affine.FactorData` |
| Desired property and sound checker | `Affine.uniqueOutput`, `Affine.factorCheck` |
| Input and candidate witness | `Affine.fixed`, `Affine.combination` |
| Required check | `Affine.FactorOK` |
| Result | `Affine.Fixed` |

The first six arguments specialize a dependent theorem. The last two declarations independently name the residual premise and the result. A plan still has to supply the premise. Running just `derive result using certify;` under this target leaves `certify.accepted requires Affine.FactorOK` open. A different feasible witness needs its own binding and evidence.

The [resolver](../audit/Resolve.lean) admits a prefix of monomorphic definitions and named inductive types, followed by nondependent proof arguments. It checks each data type after substituting earlier arguments. A parameter expecting a proof of a proposition must be discharged as a premise. Reviewed data in `Type` may contain proof fields, as in `Checker` or `Cover`. The auditor checks the dependencies of those fields even if the theorem discards the argument. Only explicitly bound universe level zero is supported for polymorphic theorems. A closed named proposition must match by name. For an application, the declaration body must equal the instantiated expression structurally. This can reject a valid reformulation. Introduce a separate reviewed proof to convert it.

The kernel rechecks every assembled proof at its supplied name. The dependency walk includes actual arguments, even an unused value that refers to an axiom. Tests change a helper under the same name, rebind the system, replace the witness type, swap a law, supply a different result or try to bind a proof directly. A separate control accepts a record with an ordinary proof and rejects one that relies on a forbidden axiom. Schema 2 rejects schema 1 locks. Replaying a historical checkout requires its matching launcher and lock. The `.ent` grammar remains unchanged.

## Proposed contract language

The following sketches describe a future frontend. They cannot be submitted to the plan reader.

### A first contract

A person verifying a program should be able to name an external subject, state a property and see which arguments remain open. The implementation stays in its original language. The smallest useful example combines two facts about the same invocation.

```text
-- Proposed for 0.1. This sketch requires the future contract frontend.
module study.field;
import lean "Field" as F;
target mul = wasm "locked:product";

contract Product(a: Bits<8>, b: Bits<8>) {
    target mul;
    mode all total;
    on_trap reject;
    requires F.table_intact(mul, pre);
    ensures result == F.polynomial(a, b);
    terminates;
    prove using auto;
}

claim Executed : F.runs_table_lookup(mul) prove using lean F.execution;
claim Algebra : F.table_agrees(mul) prove using lean F.table_proof;
bridge Lookup {
    from Executed;
    to Algebra;
    map using F.decode_arguments;
    prove using lean F.lookup_relation;
}
compose VerifiedProduct {
    use Executed, Algebra, Lookup;
    conclude Product;
    prove using auto;
}
policy release {
    require VerifiedProduct;
    evidence kernel | certified_checker;
    lock contracts;
}
```

The names in `F` stand for future declarations. The execution lemma must cover normal return, traps and termination for the declared prestate. The algebra lemma must identify the very same table. A bridge relates the machine arguments and table reads to the mathematical ones. A bare `use` list cannot derive the conclusion. The compiler must also reject circular proof dependencies. The contract's proof hint can request the composed proof, but the composition may use only its statement as a goal.

For the [measured module](MEASUREMENTS.md#field-multiplication), the ABI takes two i32 values, whereas the contract quantifies over byte values. The bridge must specify zero extension and the interpretation of the return value. A wider input contract needs a truncation rule. The environment must establish table integrity at the call. It cannot be inferred from the digest alone.

### What a user should be able to change

**Proposed behavior.** The example above describes a library author's work. For an application author the unit of reuse is a law with typed parameters. Consider this smaller sketch. The imported library supplies the proof of the split rule.

```text
-- Proposed for 0.1. This sketch requires the future contract frontend.
apply Recovery.covered_output to GlobalBytes {
    model current;
    project parse_bytes;
    witness seen_A;
    cover split_AB;
    agree A using checked_A;
    agree B using pending_B_summary;
}
```

The reviewed goal fixes the observation, permitted worlds, parser and output. Specialization must check that the witness belongs to a feasible world, the split covers that model and both summaries agree on the same bytes. The library may derive realization from an exact witness. Substituting a relaxed witness creates a realization obligation. Replacing the parser reopens agreement and the link to returned bytes. If the chosen summary cannot exclude a rival, a direct exclusion proof can target the same goal. The frontend may suggest that alternative without weakening the contract.

For execution contracts, `all` quantifies over permitted executions and `total` requires termination. The trap clause rules out traps on the declared domain. Require explicit resolution of choice, totality, errors, effects and output equivalence wherever they change the proposition. A missing mode is a diagnostic. Display resolved modes before checking the proof. The observation model has its own feasibility quantifier. The [choice controls](COMPARISON.md#checked-interpretation-changes) show why an implicit change can reverse an answer.

### Frontend contract

The proposed first surface includes `module`, `import`, `target`, limited `spec` and `assume`, `contract`, `claim`, `certificate`, `bridge`, `compose`, `policy` and proof hints. Begin with Bool, Nat, Int, explicitly sized bit vectors, finite inputs and simple expressions. A claim may refer to reviewed Lean definitions. General matrices and quantified graph syntax can wait. Record operator precedence, binder scope, literal bounds, target selection and diagnostic locations in conformance tests before freezing syntax.

- A mathematical Int does not overflow. Each machine operation needs a width, signedness and arithmetic convention. Reject ambiguous conversions.
- A witness names its claim and input. A graph minimum and a uniquely parsed payload have different claim types even if the return bytes match.
- A runtime result records the exact observations, branch, epoch and checked output. An immutable snapshot or checked reference must survive until the result is issued.
- Untrusted files cannot inject Lean commands, tactics, IO, axioms or arbitrary modules. Import approved proof declarations through an explicit interface.

### Checking a file

1. Resolve project settings, locked inputs, dependency versions and supported targets.
2. Parse the restricted surface, retain source spans and reject ambiguous bindings.
3. Translate declarations to typed [statements](SEMANTICS.md). Compare the result and referenced definitions with an independently reviewed challenge.
4. Bind each execution claim to the chosen model or module, ABI and environment. Generate obligations for representation, coverage, effects and termination.
5. Let tactics and external tools search. Replay acceptable proofs, preserve remaining assumptions and compose only by checked rules.
6. Audit the result against a separate policy. Cache changes invalidate all dependent statements, even if the top-level source text is unchanged.

The [reconstruction rules](ARCHITECTURE.md#rules-and-joins) determine what counts as completion. An empty attempt list or a failed proof strategy supplies no counterexample. A goal may be proved under assumptions and still fail the release policy. Display the logical result, exact surviving assumptions and policy decision separately.

The planned `check` command resolves syntax and types. `verify` checks required proofs and policy. `explain` reports the first unresolved premise with its source span and affected conclusions. `audit` replays an evidence bundle without repeating proof search. For verification and audit, reserve exit codes 0 for policy satisfaction, 1 for a confirmed violation of a claim or approval policy, 2 for an unresolved requirement and 3 for invalid inputs or tool failures.

### Example diagnostic

```text
GlobalBytes remains open
  proved    branch A, payload 00, exposure 17
  pending   branch B, suspended before its final constraint
  required  exclude B or prove that all its feasible words parse to 00
  retained  local certificate for A
```

An earlier exposure's completed B cannot fill that gap without a checked registration and identity relation. A useful frontend must produce this distinction for a user who has never edited Lean. The [roadmap](ROADMAP.md) calls for a separate basic example with a user-written contract, certificate and composition.
