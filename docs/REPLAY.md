# Replay a registered plan

This page documents the original `target` and `derive` grammar in `examples/`. For the contract language in `contracts/`, see [writing a contract](LANGUAGE.md#write-a-contract) and [verifying or auditing it](AUDIT.md). The drivers share proof assembly and kernel checks.

You have a candidate byte from one alignment. A second alignment was suspended. Can you certify the same byte across all permitted explanations? This walkthrough changes only a plan. Every rule it can use is already a Lean theorem.

Use Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases) with the [pinned Lean toolchain](../lean-toolchain). Run from the project root. The local cases need no external checkout, package dependencies or network after installing Lean.

```sh
elan run --install "$(cat lean-toolchain)" lean --version
lean --version
python3 tools/replay.py reader17 examples/paused.ent
```

## Find the missing premise

The last command intentionally exits with code 2. The reviewer chose `reader17` on the command line. The plan must match that choice.

```text
OPEN  reader17  Reader.GlobalBytes
Exposure 17, two permitted words, one byte under Reader.parse
line 8  join.branchB requires Reader.Right
rules   Reader.witness, Reader.realizeLeft, Reader.cover, Reader.partition, Reader.left
closure 35 statement, 107 total declarations
axioms  none
checked prefix  Reader.Witness, Reader.Realization, Reader.Coverage, Reader.Split, Reader.Left
review  <sha256>  strict-constructive
```

Line 8 refers to the join in [paused.ent](../examples/paused.ent). The last line shows the actual SHA-256 digest of [review/inputs.toml](../review/inputs.toml) in place of `<sha256>`. A changed review or policy requires another check.

[Reader.GlobalBytes](../review/Reader.lean) requires at least one feasible world and a byte of zero for every feasible world. [The prefix](../examples/paused.ent) proves that the left witness is real, that the upper set covers every accepted word, that two regions cover that set and that the left region agrees. Nothing yet proves agreement on the right. A checked prefix is useful for diagnosis. The requested conclusion stays open.

## Repair the plan

Insert `derive b using right;` before the join and add `b` as the final argument. The [complete plan](../examples/covered.ent) is small enough to inspect.

```text
target reader17;
derive seen using witness;
derive real using realize;
derive all using cover;
derive parts using split;
derive a using left;
derive b using right;
derive answer using join(seen, real, all, parts, a, b);
conclude answer;
```

```sh
python3 tools/replay.py reader17 examples/covered.ent
python3 tools/replay.py reader17 examples/repair.ent --json
```

The right region includes one infeasible word, `twin`. Its summary still suffices because both words in that region parse to the same byte. The [second repair](../examples/repair.ent) retains the witness and realization, lifts them to existence and rules out a rival directly. Both reconstruct the same root. Use the [rule signatures and proofs](../proofs/Reader.lean) and [exclusion proof](../proofs/Baseline.lean) to see exactly what those steps require.

Try replacing `using right` with `using later` in a copy. The proposed theorem also proves agreement on zero, for exposure 19. The join requires `Reader.Right` and receives `Reader.RightLater`. A name change in the plan cannot transport a fact across exposures.

## Inspect other challenges

These are the challenges with public files in `examples/`. The registry also supports `repeat` and `accumulate` through [two-call contracts](TARGET.md#two-calls) in `contracts/`. Use [the contract driver](AUDIT.md) for those files and for [a new trace](LANGUAGE.md#write-an-execution-trace).

| Reviewer input | Plan | What acceptance establishes |
| --- | --- | --- |
| `reader17` | [hand](../examples/hand.ent) or [direct](../examples/direct.ent) | The same root via two baseline proofs |
| `loose17` | [loose](../examples/loose.ent) | The actual model is unique but a coarser upper bound admits a rival |
| `reader18` | [conflict](../examples/conflict.ent) | Two feasible explanations yield different bytes |
| `sensor` | [sensor](../examples/sensor.ent) | Every natural value within one of 42 activates the threshold at 40 |
| `layout` | [layout](../examples/layout.ent) | A mathematical array lookup agrees with a byte-addressed lookup when the table is intact |
| `product` | [product](../examples/product.ent) | [Exact Wasm product](TARGET.md) with initialization and table integrity at invocation |
| `unique` | [unique](../examples/unique.ent) | All solutions project to 00 and at least one exists |
| `ambiguous` | [ambiguous](../examples/ambiguous.ent) | Two solutions have different projections |
| `inconsistent` | [inconsistent](../examples/inconsistent.ent) | The equations have no solution |
| `protocol` | [protocol](../examples/protocol.ent) | [Two-job publication](SEMANTICS.md#publication-safety) is possible and every issued byte is justified |
| `bounded` | [bounded](../examples/bounded.ent) or [direct baseline](../examples/bounded_direct.ent) | The same [bounded update](COMPARISON.md#one-bounded-computation) with success and exceptional outcomes |
| `net` | [net](../examples/net.ent) | The graph goal via a checked vertex enumeration and mathematical net flow |
| `graph` | [graph](../examples/graph.ent) | Optimality and an exact gap on a fixed two-edge cycle using Qristal |
| `qristal17` | [upstream](../examples/upstream.ent) | The exposure 17 result through Qristal's geometry cover theorem |

For the last three cases, set `q` to a Git repository containing the [reviewed revision](../review/inputs.toml). The [optional setup](../experiments/README.md#optional-qristal-studies) obtains it. The launcher reads the selected Git blobs and checks both digests when running all three cases. It ignores working tree edits.

```sh
python3 tools/replay.py net examples/net.ent --qristal "$q"
python3 tools/replay.py graph examples/graph.ent --qristal "$q"
python3 tools/replay.py qristal17 examples/upstream.ent --qristal "$q"
```

## Read a report

| Exit | Meaning | What to do |
| ---: | --- | --- |
| 0 | ACCEPTED | Inspect the exact goal, domain and axiom list before using it |
| 1 | REJECTED | Check the target, premise names, source lock and axiom policy. Rejection alone proves no negation |
| 2 | OPEN | Supply a missing premise or try another derivation of the same goal |
| 3 | INVALID | Repair the plan, input path, toolchain or resource failure and run again |

With `--json`, a completed review identifies the challenge, scope, policy, Lean revision, review file digest and plan digest. `statement` lists the transitive declarations of the goal. `dependencies` also includes the rules successfully assembled, substituted declarations and their dependencies. `used` names those rules in order. `imports` gives the [typed substitutions](LANGUAGE.md#reviewed-specializations), ordered laws and result for each specialized application. `checked` lists the propositions that passed kernel rechecking after the axiom policy passed. A policy failure can report a dependency `path` without a checked prefix. A parse or setup failure can stop before these fields exist.

For the `product` challenge, `--artifact` also reports the candidate size and SHA-256. Require both exit 0 and `matched_image` set to `Product.image` before applying the result to that file. After the launcher accepts the input files and builds the reviewed modules, the auditor compares the supplied file before parsing the plan. A mismatch returns `REJECTED` even for an empty plan. A matching file can still yield `OPEN` or `INVALID`. Its `matched_image` identifies the bytes only. A size or encoding error in the launcher can stop the check earlier. See [the contract and prestate](TARGET.md).

This is an experimental diagnostic format. Save the plan, the reviewed sources and the independently selected challenge to repeat a result. The plan launcher accepts no report as evidence. The [contract driver](AUDIT.md) rechecks an entire derivation before accepting a bundle. See the [grammar](LANGUAGE.md#plan-grammar), [validation results](VALIDATION.md) and [trust boundary](../SECURITY.md).
