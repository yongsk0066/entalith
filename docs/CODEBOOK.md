# Check an encoder and its readers

Suppose a generator returns a byte value followed by a short codeword. One reader knows the whole codeword. Another reader has lost a bit. They need different answers from the same encoder. Can they share one proof that every row of the table has the intended spelling?

The `codebook` profile checks a complete octet domain. It can prove a common reading or certify that no such reading exists. Each successful consumer includes the encoder guarantee, even for records its filter rejects. The [ordinary observation study](../experiments/application/README.md) only asks about the inputs compatible with one observation. It was completed on 0.7 before participants had access to this extension.

## Verify and send the graph

Use a [trusted installation](AUDIT.md#prepare-once) at the repository root. No Rust build, registry access or Qristal checkout is required to check these tables.

```sh
work=$(mktemp -d)
bin/entalith project contracts/literals/project.json --expect goals/literals/roots.json \
  --bundle "$work/literals.vproof"
bin/entalith audit-project "$work/literals.vproof" --expect goals/literals/roots.json \
  --source contracts/literals/project.json
```

Expect `ACCEPTED` and `AUDITED` with four selected roots. The [author manifest](../contracts/literals/project.json) provides seven modules. The reviewer chooses [the four contracts](../goals/literals/roots.json), the complete sibling questions and the [allowed module names](../goals/literals/reads.scope.json). The packet also contains the source. For a review against the independent questions alone, omit `--source`. [Protect the parent directories](../SECURITY.md).

| Provider | Root | Required result |
| --- | --- | --- |
| [Original](../contracts/literals/Original.ent) | [Bank](../goals/literals/Bank.json) | Inputs 66 and 74 both give 64 under mask 224 |
| Original | [Exact](../goals/literals/Exact.json) | With the missing bit restored, only 66 fits |
| [Reverse](../contracts/literals/Reverse.ent) | [BitOrder](../goals/literals/BitOrder.json) | After reversal, 66 and 82 give 64 |
| [Fold](../contracts/literals/Fold.ent) | [CaseLoss](../goals/literals/CaseLoss.json) | 66 and 98 give different readings for the same record |

A successful `CaseLoss` proves an explicit conflict. A request for a unique answer on those inputs fails. Changing a table or its revision requires a new independent selection and fresh evidence. The [source of the observations](../experiments/application/registry/README.md) and its link to the recorded values have separate checks.

## Write a provider

In one `import codebook;` module, name the width of the codeword in bytes from 1 to 7 and an unsigned 32-bit epoch. The [complete example](../contracts/literals/Original.ent) begins with

```ent
module Original;
import codebook;
contract generator = encoding 7 at 811;

table samples {
  map 0 000102030405060708090a0b0c0d0e0f;
```

Finish the table in the following order. Each kind has sixteen lines indexed 0 to 15, each holding sixteen consecutive entries. Write `kind index hex;` with lowercase hex in byte order, two digits per byte and no separators.

| Kind | Entry indexed by | Bytes per entry |
| --- | --- | --- |
| `map` | Original input | One mapped byte |
| `code` | Mapped byte | Exactly the declared width, including all padding |
| `read` | Original input | One value byte followed by exactly that many code bytes |

Close the block with `}`, write `claim correct using certify(samples);` and `conclude correct;`. Export `correct` in the manifest. A checked export is available only after the complete module succeeds. The library permits arbitrary byte maps and fixed-width encodings. Neither injectivity nor a particular escape convention is implicit.

**The provider's obligation.** For every original input `i` below 256, let `j` be `map[i]`. The value byte of `read[i]` must be `j` and the remaining bytes must equal `code[j]`. Packing the first byte as least significant gives `record(i) = j + 256 * code(j)`. The [certification proof](../library/codebook/Contract.lean) checks all 256 indices in sixteen groups of sixteen. The `transfer` theorem shows for every mask and retained pattern that a test on the returned code equals the same test on the encoding of the mapped byte.

## Ask a question

Here is the entire [bank reader](../contracts/literals/Bank.ent).

```ent
module Bank;
import codebook;
contract bank = unique 64 under 224 at 811;

filter archive mask fffff7ffffffff value 62274227000000 {
  witness 66;
}

claim spelling using borrow(Original, correct, archive);
compose result using recover(spelling);
conclude result;
```

The filter examines the code bytes. A match needs every retained bit and allows both values for a bit omitted by the mask. Here the original input's top three bits matter. `under 224` preserves those positions, so the numeric answer is 64. In [the original observation question](../experiments/application/registry/base/goal.json), the same three bits read in increasing order give `010`.

A `unique` reader supplies one octet as a witness. The checker proves that the witness fits and that **every** matching input gives the stated result after applying the projection mask. Empty filters with no matching rows cannot prove a value. A zero projection is allowed if the question asks for it.

To see a failed proof, work on a copy of the project and change `witness 66;` to `witness 10;` in `Bank.ent`. Run `project` with `--json`. The reported line is 6. The table guarantee `spelling` still checks. The filter witness fails at `recover`, so `affected` lists `archive`, `result` and `bank`. No packet is issued.

[Move the missing bit](../experiments/application/registry/README.md#which-bit-can-the-archive-lose) from position 19 to 21. The same provider proof can now support a conflict. The observations admit inputs 66 and 98, yielding 64 and 96 under the same projection. Both the independent question and the reader must reflect the new mask.

A different way to lose the guarantee is to fold case and keep the original mask. Here is [that conflict reader](../contracts/literals/CaseLoss.ent).

```ent
module CaseLoss;
import codebook;
contract bank = conflict under 224 at 811;

filter archive mask fffff7ffffffff value 62274227000000 {
  witness 66 98;
}

claim spelling using borrow(Fold, correct, archive);
compose result using refute(spelling);
conclude result;
```

A `conflict` reader supplies two inputs. Both must fit and their projections must differ. [The library](../library/codebook/Contract.lean) derives that every proposed common answer fails. A stale positive proof alone would leave the cause unresolved.

## Choose one layout before the writer changes

The four readers use particular observations. What if the archive must support **every** input before and after bit reversal? A [separate Lean proof](../experiments/application/Archive.lean) gives a common minimum of 17 copied positions for a reader that knows which writer ran. The language checks the [resulting 338 questions](../experiments/application/registry/README.md#check-all-the-reachable-readings) and refuses a wrong answer to each one.

The writer is essential information. Both writers produce the same set of 169 retained values, yet 149 of the answers change. A reviewer must select the correct table even if the mask and visible bytes agree.

## Which questions have evidence?

The [certificate equivalence](../experiments/projects/Decisions.lean) starts with a typed table and query. A passing table check plus a passing reader check with arguments below 256 exists **if and only if** the contract holds. To recover a value, any matching input can witness existence. To prove a conflict, give two matching inputs on which the chosen bits differ. If nothing matches, neither route can succeed. This covers every mask and projection, including zero.

The [expression check](../experiments/projects/TableReadback.lean) asks a separate question. Can the table and the entire query be recovered from the proposition sent to the kernel? It checks the actual conclusion of each reader rule, as well as agreement between the provider's conclusion and the reader's sole premise. This includes the epoch, the ordering of the rows and codewords the filter never selects. Neither argument guarantees parsing, completion within a resource budget or a match between the supplied data and a program run.

## Independent question and limits

Use `entalith.codebook/1` for each root. `width` and `epoch` have the provider limits. `mapping`, `codes` and `records` are arrays of sixteen hex strings each, with the exact chunk sizes above. `mask` and `retained` are hex strings of `width` bytes. Set all unselected retained bits to zero. `project` is an unsigned byte and `answer` is an unsigned byte or the string `"conflict"`. See the [Python](../tools/codebook.py) and [Lean](../language/CodebookGoal.lean) readers. They must agree on the canonical bytes and decoded target. A consumer must borrow a checked export for that exact table.

- Use [project mode](PROJECTS.md#choose-the-files) or a project request in a [session](SESSION.md). One project has one profile. Only a provider exports a proof about a table. Every selected root is a consumer. Use one table or one filter per module.
- Offline syntax highlighting covers these forms. Checking a single file in the editor cannot resolve the independent project and its imports. Use the project commands above for a decision.
- A codebook export names its checked step and theorem. It carries no second table or projection recipe. The exact table is part of the proposition, and the full submitted source travels in the packet. The issuer can share checked dependencies within this graph. The auditor expands and rechecks all evidence.
- This profile cannot certify a Rust implementation, derive its byte map, choose a question, or authenticate measurements. An independent reviewer must check where the bytes came from. The [additional correspondence proof](../experiments/application/Literal.lean) concerns the original three masked questions. The full-byte `Exact` question has its own codebook proof.

## What the extension cost

The separate [library](../library/codebook/Contract.lean), [goal](../language/CodebookGoal.lean), [elaborator](../language/Codebook.lean), [term construction](../language/CodebookTerms.lean), [driver](../language/CodebookMain.lean) and [host reader](../tools/codebook.py) occupy 389 physical lines. Extracting shared provider assembly and hex parsing reduced this count from [411 in 0.8](https://github.com/yongsk0066/entalith/blob/v0.8.0/docs/CODEBOOK.md#what-the-extension-cost). The [independent tests](../tests/test_codebook.py) also exercise a counter with a reflected binary encoding at every width. Across seven questions the tests enumerate the original 256 inputs directly from returned bytes, varying the filter position, retained bits and projection. For each question one of recovery and conflict passed. The opposite request failed without a packet. A separate test with no matching rows rejected a request for zero even under a zero projection. The seven source files and manifest occupy 28,206 bytes. The reviewer files occupy 35,670 bytes. The complete example packet occupied 405,092 bytes under [this review](VALIDATION.md).

Outside the profile, the parser and index gained declarations and names. Standalone analysis reports that a project is required. [Ground expressions](../language/Ground.lean) were extracted from the observation term builder. The registry and goal selection gained a project-only schema, and the host inventory gained the reader. The server resolves local table and filter references. The offline grammars, tests, CI and lock changed. Preparing the shared module driver, linking, report and permission handling was itself 0.8 work. The [project driver](../language/ProjectDriver.lean) now separates export data from proposals and checks the representation of each ground judgment before replay. The [registry](../review/profiles.toml) selects a schema by name. Built-in host decoders, syntax, editor roles and the reviewed import inventory still need explicit integration for a new schema. Core and kernel policy stayed fixed. The [isolated import comparison](../experiments/projects/entries.json) measures the compilation consequences.

The first prototype needed a shallower traversal to stay within elaboration limits. The provider and consumer proofs, negative cases and integration checks were developed separately during the participant trials. There was no isolated implementer stopwatch. These source and packet costs are additional to the [observed author times](../experiments/application/EFFORT.md).
