# Writing Entalith contracts

An alarm is on whenever two input bits disagree. The wire order is uncertain. The words `10` and `01` disagree at both positions but identify the same alarm state. A reviewer wants a proof about the alarm across **all** compatible words.

[Use the contract driver](AUDIT.md) for `contracts/`. To check the behavior of a compiled file, start with [an execution trace](#write-an-execution-trace) or [a decision about the returned value](SAMPLING.md). The earlier [plan grammar](#plan-grammar) in `examples/` has its own entry point. Both compile proof steps to the same [typed assembler](../audit/Assemble.lean).

Use [proof repair](REPAIR.md) to compare changes to an existing contract. Use [analysis](ANALYSIS.md) or an [editor](EDITOR.md) to inspect a rule and its argument slots before checking the proof. For example, `call` at the start of a trace event is a keyword. In [the repeated-call contract](../contracts/repeat.ent#L14), both occurrences inside the composition name the same earlier proof. The middle argument must establish its frame condition.

## Write a contract

First fix the question in a separate file. This is [goals/parity.json](../goals/parity.json). The goal contains no proof strategy, witness or local source names.

```json
{
  "format": "entalith.observation/1",
  "epoch": 6,
  "answer": "1",
  "branches": [
    {
      "id": 20, "inputs": 2,
      "equations": ["11"], "rhs": "1",
      "project": ["10", "01"], "offset": "00",
      "observe": ["11"], "bias": "0"
    }
  ]
}
```

Now write [contracts/parity.ent](../contracts/parity.ent). The first printed digit names position zero. A mask selects the digits to XOR. Here `11` selects both input bits.

```text
module Parity;
import affine;
contract status = unique bits 1 at 6;

-- The projected word can be 10 or 01. Its parity is fixed.
branch pair id 20 inputs 2 {
  equation 11 = 1;
  project 10 xor 0;
  project 01 xor 0;
  observe 11 xor 0;
}
certificate swap for pair at 6 observes 1 {
  witness 10;
  mix 1;
}
claim stable using factor(swap);
compose output using agree(stable);
conclude output;
```

- `equation 11 = 1;` restricts the possible words. The first two `project` rows copy the bits, and `observe` takes their parity.
- `witness 10;` demonstrates that a solution exists. For `observes 1` we need one combination of the equations for the public bit. `mix 1;` selects the sole equation. Its left side equals the composed observation row. Its right side gives the requested answer.
- `factor` checks that argument for every solution. `agree` requires every branch in the declared order. The conclusion includes existence and agreement. See [the proof](SEMANTICS.md#public-observations).

```sh
bin/entalith check contracts/parity.ent --expect goals/parity.json
bin/entalith explain contracts/parity.ent --expect goals/parity.json
```

Try replacing `mix 1;` with `mix 0;` in a copy. The widths still type-check. Verification rejects the failed row combination and identifies the affected certificate, claim, composition and contract. Replacing the witness with `01` preserves the proof.

## Choose what to certify

In [recovery.ent](../contracts/recovery.ent) the western projection is `00` and the eastern one is `11`. The eastern observation inverts both bits. Both branches must prove `00` at epoch 17. Run `bin/entalith explain contracts/recovery.ent --expect goals/recovery.json`.

| Certificate | Meaning of each `mix` row | Rule and result | Remaining work |
| --- | --- | --- | --- |
| `gives bits` | Reconstruct one projection row | `factor` gives `Raw` at this source and value | `bridge name using observe(raw);` checks that the observation maps that value to the public answer |
| `observes bits` | Reconstruct one row of the composition of projection and observation | `factor` gives `Aligned` for this branch, epoch and public answer | Pass the result directly to `agree` |
| `impossible` | Derive a contradiction from the equations | `contradiction` gives `Vacant` | Pass the result to `agree` and supply a feasible sample on another branch |

For `gives` and `observes`, count one `mix` bit per equation and one row per certified bit. An `observe` mask has one bit per `project` row. Use one `observe` row per bit of the public answer. For projection $Fx+c$ and observation $Gy+d$, the public offset is $(Gc) \oplus d$. See the [composition law](SEMANTICS.md#public-observations). Check affine offsets separately from linear masks. For example, in the western branch, `110` XOR `011` is `101`. The mask `11` selects both equations. The right sides give `1` XOR `0`. The projection offset `1` changes that result to `0`. Changing a coefficient, offset or epoch changes the question even if one witness still yields the same bits.

If the projection is ambiguous, try `observes`. The branch referenced by `for` supplies the numeric id and column order. The verifier compares these with the independent model. A certificate repeats the epoch. The name alone cannot authenticate the origin of evidence.

### Account for an impossible branch

In [gate.ent](../contracts/gate.ent), one branch requires $x=1$ and the other requires both $x=0$ and $x=1$. Selecting both equations in the second branch gives $0=1$ by XOR. No witness exists there. Keep both branches in the [goal](../goals/gate.json) and give the second one a single combination.

```text
certificate absent for dead at 5 impossible {
  mix 11;
}
```

Use `claim empty using contradiction(absent);` and pass `empty` in the corresponding slot of `agree`. It cannot supply an observed value. At least one branch must establish the answer with a feasible witness.

```sh
bin/entalith explain contracts/gate.ent --expect goals/gate.json
```

Change `mix 11;` to `mix 10;` in a copy. Only one equation remains selected, so the verifier rejects the attempted contradiction. If you simply omit the certificate and use the family form below, the proof remains open.

## Combine branches

The [explicit form](../contracts/telemetry.ent) names each fact and its dependencies. The [family form](../contracts/family.ent) checks the same [two-board goal](../goals/telemetry.json) with one projection certificate and one observation certificate.

**Infer a projection.** With `claim reading using infer(pair);`, the [elaborator](../language/Infer.lean) solves the equations, setting free bits to zero, and expresses each projection row as a combination of equation rows. It constructs the same kind of witness as a `gives` certificate. The kernel checks the proof on `verify`. Try [Pulse](../contracts/board/Pulse.ent) against [its own question](../goals/board/Pulse.json). An inconsistent system or a projection with a free bit leaves `infer` open. You can still supply a contradiction proof or prove a narrower observation directly. Choose one source of evidence per branch.

**Borrow a projection.** In a [project](PROJECTS.md#choose-the-files), `claim flags using borrow(Board, reading, pair);` selects an earlier module, an exported claim and a local branch. The [worked example](PROJECTS.md#follow-an-edge) shows two views of the same proof. A [projection group](PROJECTS.md#export-only-the-projections) is a project helper with an explicit epoch per branch. It can provide facts to several contracts without having to prove another public answer.

```text
compose status using agree over branches;
conclude status;
```

Use this as the only proof step before `conclude`. The [elaborator](../language/AffineProof.lean) visits branches in goal order, selects their certificates by branch, emits a `factor` application and adds `observe` only for a projection. For an impossible branch it emits `contradiction`. It supplies all results to `agree` in order. No witness is inferred. A missing certificate leaves the first such branch open. Later branches have no checked steps in that prefix. `explain` shows the expansion with source locations. It can flag later omissions and bad evidence as advisories without treating them as checked. JSON marks the generated steps.

## Reviewed imports

A registered interpretation can be selected explicitly. The [reader](../contracts/covered.ent) starts this way.

```text
module Reader;
import reviewed reader17;
contract payload = Reader.GlobalBytes;
```

Here `--expect reader17` determines the allowed [theorems and approved module](../review/challenges.toml). The source must match the import and exact interpretation. Use `claim` for a rule with zero proof premises. Use `compose` for a rule requiring earlier results. A registered argument may be an approved [specialization](#reviewed-specializations). For example, [unique.ent](../contracts/unique.ent) applies a generic certificate theorem to the original fixed affine system. The contract file has no authority to register a theorem or replace an argument.

The [product example](../contracts/product.ent) uses the interpretation `Product.Contract`. The [repeat](../contracts/repeat.ent) and [accumulate](../contracts/accumulate.ent) examples derive [universal results about two calls](TARGET.md#two-calls). A new universal contract needs a reviewed interpretation and proof. A new finite record can use `import wasm` with no registry edit. Arbitrary Lean imports, host expressions, tactics, implicit arithmetic conversions and user-defined execution semantics are outside this version.

## Write an execution trace

A program stores the low byte of `y` at `x`, then loads the byte at `x + 1`. At the last address of a page the store can succeed before the load traps. What can a caller observe after that trap? Does another call succeed once memory grows?

Run the [88-byte example](../experiments/wasm/images.py) from the repository root. It has no entry in the rule registry. You can also use your own file within the [supported grammar](TARGET.md#supported-binary-grammar).

```sh
work=$(mktemp -d)
python3 experiments/wasm/images.py neighbor "$work/neighbor.wasm"
bin/entalith verify contracts/neighbor.ent --expect goals/neighbor.json \
  --artifact "$work/neighbor.wasm" --bundle "$work/neighbor.vproof"
bin/entalith audit "$work/neighbor.vproof" --expect goals/neighbor.json
```

The reviewer fixes [the goal](../goals/neighbor.json) independently. All six fields are mandatory. The digest is 64 lowercase hex digits. The build label and export are identifiers. The function cannot be named `memory`. The only supported ABI takes two i32 operands and returns one i32. The build label identifies the reviewer's intended build and provides no source provenance.

```json
{
  "format": "entalith.wasm/1",
  "build": "hand_v1",
  "export": "neighbor",
  "abi": "i32_i32_to_i32",
  "image_sha256": "7944da5f495658c7120da9d87ca1c1dd73a1f06a30115f73081b3593a059db9c",
  "events": [
    ["call", 0, 12, 42],
    ["byte", 0, 12],
    ["trap", 65535, 259],
    ["byte", 65535, 3],
    ["grow", 1],
    ["call", 65535, 259, 0],
    ["write", 65536, 255],
    ["call", 65535, 7, 255],
    ["byte", 65535, 7]
  ]
}
```

The author gives [the matching record](../contracts/neighbor.ent). Start at a fresh instantiation. Each row uses the memory left by the previous row. The single `execute` rule constructs a proof about the entire sequence.

```text
module Boundary;
import wasm;
contract next = invoke neighbor abi i32_i32_to_i32 build hand_v1;

trace edge {
  call 0 12 returns 42;
  byte 0 equals 12;
  trap 65535 259;
  byte 65535 equals 3;
  grow 1;
  call 65535 259 returns 0;
  write 65536 value 255;
  call 65535 7 returns 255;
  byte 65535 equals 7;
}
claim evidence using execute(edge);
conclude evidence;
```

`259 mod 256 = 3`. In the third event the store reaches address 65,535. Its following load at 65,536 traps. The next event observes 3 at the old address. Growth by one page exposes a zero at 65,536. A host write there changes the next return to 255.

| Event | Question or action |
| --- | --- |
| `call x y returns v;` | Require a normal return with exact unsigned i32 bit pattern `v` |
| `trap x y;` | Require an actual out-of-bounds trap, retaining earlier stores |
| `byte a equals b;` | Require an in-bounds byte at `a` with value `b` |
| `write a value b;` | Change this one in-bounds byte |
| `pages n;` | Require exactly `n` pages of 65,536 bytes |
| `grow n;` | Assume a successful extension by `n` pages, preserving old bytes and zeroing new ones, up to 65,536 pages in total |

Try two changes. Changing `equals 3` to `equals 0` in the source alone disagrees with the independent event. Changing the expectation on both sides asks a new question. The kernel rejects that trace at the fourth event. Neither attempt proves a rollback. [Execution edits](../experiments/execution/README.md#editing-a-trace) also change program bytes, build identity, ABI and table state.

Try [assembling two programs](../experiments/execution/README.md#assemble-your-own-file) with a different order of reads and writes. The same trap now leaves different bytes. For compiled examples see [an accumulator session](../contracts/session.ent) and [a Rust program changed in one line](../experiments/status/README.md). A finite trace only proves the chosen events. To establish a rule for every permitted prestate and input use a [reviewed two-call contract](TARGET.md#two-calls).

## Prove a decision from sampled data

The [early reader](../contracts/sampling/early.ent) proves `unique 00`. Supply the [goal](../goals/sampling/reader.json) and a separate `--artifact`. Follow the [interrupted search](SAMPLING.md) to build, stop and audit a proof.

The exact fields of `entalith.sampling/1` are `format`, `export`, `abi`, `image_sha256`, `epoch`, `observed`, `credits`, `worlds` and `decision`. Choose an ASCII export name other than `memory`, the ABI `i32_i32_to_i32` and the lowercase SHA-256 of the supplied bytes. `observed` gives inclusive lower and upper limits in half codes. Each ordered row supplies exactly `id`, `taps`, `ideal` and `byte`. Both pairs are in left-to-right order. The epoch applies to every row and every event. A new exposure starts a new review. `decision` is `{"unique":"00"}` with any one byte, `"conflict"` or `"inconsistent"`.

Write the same alternatives and observation in the source. The author chooses the evidence. Start with `claim measured using calibrate(frame);`. Direct exclusion takes that result as its only argument. For scheduled evidence, use `claim path using dispatch(jobs);`, then `compose bounds using cover(measured, path);` and `compose decision using resolve(bounds);`. The checker compares the independent fields even when direct exclusion omits the schedule.

| Operation | Required state and effect |
| --- | --- |
| `take` | Running with credit, no live ticket and the named head at the front. Reserve one group and spend one credit. Serials start at 1 and increase by 1 |
| `cancel` | Match the live ticket. Retire it while preserving the queue and remaining balance |
| `pause`, `resume` | Name the current epoch. Pause only when running without a lease. Resume only when paused |
| `split` | Match the live ticket. Replace its group with a nonempty prefix and nonempty suffix in order |
| `witness` | Match a singleton ticket and its exact return inside the band. Add that candidate to the seen list |
| `prune` | Match the ticket and prove every member of its group misses the band |
| `narrow` | Match the ticket. Keep in order exactly the candidates whose error interval admits an [even return in the band](SEMANTICS.md#which-values-can-be-returned). Drop the group if none survive |

A ticket names the serial, epoch, owner and first candidate ID. Finishing a job releases its ticket. A refused event stops this derivation. `keep;` means zero retained IDs. A schedule binds to the named candidates block. An unused schedule is invalid. [Analysis](ANALYSIS.md) shows which events feed `dispatch`.

The [event limit](../language/Sampling.lean) accommodates a complete binary partition of 16 candidates. It takes 15 splits and 16 singleton jobs. Each reservation needs a `take` and a submission. One pause and resume before every reservation, including the first, brings the total to 124. Cancellations, repeated pauses and extra jobs share this allowance. Credits are a separate limit.

A schedule can leave groups pending when all tickets are retired and the [bounds determine the request](SEMANTICS.md#coverage-at-a-pause). A refuted request fails even when there is no single forced answer. A live ticket always leaves `resolve` open. Direct exclusion uses no tickets.

## Select a graph or a change

The [address profile](ADDRESS.md) uses two project modules. A provider certifies a graph request. A consumer supplies a vertex and borrows the **whole** graph premise. The reader independently chooses the run, coordinates, edges, recorded cuts, masks, erasures and required result. Graph representatives and alternative assignments are evidence.

For an affine contract, [select a separate judgment](CHANGE.md) to prove preservation or refute a proposed answer. These evidence files are data in JSON. An ordinary `.ent` source still asks for its original contract. A failure on that contract never selects an alternative goal.

## Contract grammar

One record per nonblank, noncomment line. A brace ending a block occupies its own line. Spaces and tabs separate words, punctuation may touch words, names are case sensitive, and a comment starts with `--` after optional indentation and occupies the whole line.

```text
file      = "module" name ";" ( contract | group )
contract  = ( affine | wasm | sampling | reviewed | codebook | address ) "conclude" name ";"
address   = "import" "address" ";" "contract" name "=" ( provider | focus )
scope     = "run" nat "anchor" nat "excess" nat ";"
provider  = scope "graph" name "revision" hex40 "build" hex64 "{"
            point+ row+ axis axis "both" bits ";" "erasures" nat* ";" "}"
            "claim" name "using" "certify" "(" name ")" ";"
point     = "point" nat signed signed ";"
row       = "row" nat nat nat signed signed nat signed signed ";"
axis      = "axis" ( "x" | "y" ) "mask" bits ";" "groups" nat+ ";"
            arc* "reps" nat nat nat ";" "alternative" signed* ";"
arc       = "arc" nat nat nat nat nat ";"
signed    = nat | "n" positive
focus     = ( "fixed" | "movable" ) scope "focus" name "{" "vertex" nat ";" "}"
            "claim" name "using" "borrow" "(" name "," name "," name ")" ";"
            "compose" name "using" "locate" "(" name ")" ";"
codebook  = "import" "codebook" ";" "contract" name "=" ( encoder | reader )
encoder   = "encoding" nat "at" nat ";" "table" name "{" chunk+ "}"
            "claim" name "using" "certify" "(" name ")" ";"
chunk     = ( "map" | "code" | "read" ) nat hexbyte+ ";"
reader    = ( "unique" nat | "conflict" ) "under" nat "at" nat ";"
            "filter" name "mask" hexbyte+ "value" hexbyte+ "{"
            "witness" nat nat? ";" "}"
            "claim" name "using" "borrow" "(" name "," name "," name ")" ";"
            "compose" name "using" ( "recover" | "refute" ) "(" name ")" ";"
group     = "import" "affine" ";" "contract" name "=" "projections" ";"
            subject+ inference+
subject   = "branch" name "id" nat "inputs" nat "at" nat "{" equation+ projection+ "}"
inference = "claim" name "using" "infer" "(" name ")" ";"
affine    = "import" "affine" ";"
            "contract" name "=" "unique" "bits" bits "at" nat ";"
            branch+ cert* ( step+ | family )
wasm      = "import" "wasm" ";"
            "contract" name "=" "invoke" name "abi" "i32_i32_to_i32" "build" name ";"
            "trace" name "{" event+ "}"
            "claim" name "using" "execute" "(" name ")" ";"
event     = "call" nat nat "returns" nat ";" | "trap" nat nat ";"
          | "byte" nat "equals" nat ";" | "write" nat "value" nat ";"
          | "pages" nat ";" | "grow" nat ";"
sampling  = "import" "sampling" ";"
            "contract" name "=" decision "at" nat "sample" name "band" nat nat "credits" nat ";"
            "candidates" name "{" world+ "}" [ schedule ] step+
decision  = "unique" hexbyte | "conflict" | "inconsistent"
world     = "world" nat "at" nat "taps" nat nat "ideal" nat nat "byte" hexbyte ";"
schedule  = "schedule" name "for" name "using" ( "symmetric" | "directed" ) "{" job* "}"
job       = ( "take" | "cancel" | "prune" ) ticket ";"
          | ( "pause" | "resume" ) "at" nat ";"
          | "split" ticket "after" nat ";"
          | "witness" ticket "returned" nat ";"
          | "narrow" ticket "keep" nat* ";"
ticket    = nat "at" nat "owner" nat "head" nat
hexbyte   = [0-9a-f][0-9a-f]
reviewed  = "import" "reviewed" name ";"
            "contract" name "=" registeredGoal ";" step+
branch    = "branch" name "id" nat "inputs" nat "{"
            equation+ projection+ view+ "}"
equation  = "equation" bits "=" bit ";"
projection= "project" bits "xor" bit ";"
view      = "observe" bits "xor" bit ";"
cert      = "certificate" name "for" name "at" nat ( factor | refutation )
factor    = ("gives" | "observes") bits "{" "witness" bits ";" ( "mix" bits ";" )+ "}"
refutation= "impossible" "{" "mix" bits ";" "}"
step      = ("claim" | "bridge" | "compose") name "using" name [ arguments ] ";"
arguments = "(" name { "," name } ")"
family    = "compose" name "using" "agree" "over" "branches" ";"
name      = [A-Za-z][A-Za-z0-9_]{0,63}
nat       = "0" | [1-9][0-9]*
bits      = bit+
bit       = "0" | "1"
```

`registeredGoal` is the literal dotted name from the selected registry entry. The grammar describes complete sources. The driver also diagnoses incomplete proofs. Contract, block and step names share one namespace. The module name labels the document. Arguments refer to earlier proof steps, except for the certificate of `factor` or `contradiction`, the trace of `execute`, the candidates of `calibrate`, the schedule of `dispatch`, the local branch of `infer`, the table or graph of `certify` and the three names supplied to `borrow`. The single-file affine forms are `claim` with `factor`, `infer` or `contradiction`, `bridge` with `observe` on a raw claim, and `compose` with `agree`. Every step must contribute to the conclusion. A missing final premise can leave a proof open. A forward reference is invalid.

[Address modules](ADDRESS.md#fields-and-limits) require project mode. Write the x axis before y. The tokens `hex40` and `hex64` use exactly 40 and 64 lowercase hexadecimal digits respectively. A signed negative coordinate uses `n` followed by a positive decimal magnitude without a leading zero. For example `n7` is −7. Use `0` for zero. Goal JSON uses ordinary signed integers.

[Codebook modules](CODEBOOK.md) require project mode. Each `hexbyte+` is a single lowercase hex token. A provider has 16 consecutive chunks of each kind in the order shown, each numbered from 0. Use a width of 1–7 bytes. Each chunk holds sixteen entries. Mapping entries are one byte, codes have the declared width and records have one additional leading byte. Use a single input and `recover` for `unique`, two inputs and `refute` for `conflict`. Witnesses, the numeric answer and the projection after `under` are unsigned bytes. Both filter tokens have exactly the code width. The epoch must fit an unsigned 32-bit integer and agree with the borrowed table.

| Input | Limit |
| --- | --- |
| Source | ASCII with LF or CRLF, 16,384 bytes, 512 bytes per line before LF, 256 noncomment records |
| Proof | 64 written steps, 1,024 expansion units with repeated uses counted each time |
| Invocation image | 1–1,024 bytes, at most 128 operations across setup, block and finish |
| Trace | 1–16 ordered events with at least one `call` or `trap`. Both input and expected result are unsigned i32 bit patterns. Addresses use the same range, bytes use 0–255, page counts use 0–65,536 |
| Sampling | 1–16 worlds, distinct IDs, 0–124 events, 1–1,024 image bytes and the [recognized code](../library/sampling/Program.lean). All decimal fields are unsigned 32-bit integers |
| Sampling domain | Taps 0–255, ideals 0–1,020 in quarters within one quarter of each tap, ordered band 0–510 in half codes, two lowercase hexadecimal digits per byte |
| Address | 25 vertices, 27 tagged rows, 3 groups per axis, at most 54 recorded arcs per axis and 100 erasure indices |
| Epoch and branch id | Decimal 0 through 4,294,967,295 without redundant leading zeroes |
| Alternatives | 1–8 branches, distinct numeric identifiers, at most one certificate per branch |
| Dimensions | 1–32 input bits, 1–16 rows each for equations, projection and observation |
| Goal file | ASCII JSON up to 65,536 bytes, exact field sets, no duplicate keys or floating-point values |

For affine models, the goal decoder also checks an aggregate size bound. Start with five records for the header, family step and conclusion. Add five per branch for the two blocks and a witness, then one per equation, one per projection and two per observation. This count must fit in 256 records. It reserves room for a compact `observes` proof of the given shape. A particular spelling still has to satisfy the byte and line limits.

All branches have the same public width. Their input, equation and projection widths may differ. Every mask, answer, offset, bias, witness and combination has its exact declared or inferred width. `rhs` is ordered by equation, `offset` by projection row and `bias` by observation row. JSON integers must be integers even for 0 and 1. Source spans use one-based positions with an exclusive end column and count each tab once.

The [source parser](../language/Source.lean) and [goal decoder](../tools/goals.py) read different representations. The checker compares every semantic field and elaborates the requested type from the independent input. Source names, presentation and choice of witness may change while the goal stays fixed. Both readers are trusted code. See [validation](VALIDATION.md) for exercised limits and counterexamples.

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

The [reader](../audit/Plan.lean) accepts ASCII, spaces, tabs, LF or CRLF, blank lines and whole-line comments beginning with `--` after indentation. For compatibility it also tolerates carriage returns at record edges and inside comments. New contracts use the [stricter line endings](#contract-grammar). Keywords and names are case sensitive. Use a unique step label for each derivation and refer only to earlier labels. Every step must reach the conclusion. Use the bare rule name for a leaf. Parentheses require at least one argument.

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

The kernel rechecks every assembled proof at its supplied name. The dependency walk includes actual arguments, even an unused value that refers to an axiom. Tests change a helper under the same name, rebind the system, replace the witness type, swap a law, supply a different result or try to bind a proof directly. A separate control accepts a record with an ordinary proof and rejects one that relies on a forbidden axiom. Schema 2 rejects schema 1 locks. Replaying a historical checkout requires its matching launcher and lock. This grammar applies to `examples/` under the original launcher.
