# Carry or refute a guarantee

A writer changes how a Rust byte literal is stored. Its consumer asks for three bits. [Reversing the bits](../contracts/changes/registry-repair.ent) invalidates one witness. [Folding case](../contracts/changes/registry-loss.ent) lets the same retained data come from two different banks. These changes require different proofs.

The reviewer selects the observation with `--expect` and the judgment with `--claim`. Use the [ordinary route](REPAIR.md#compare-two-observation-goals) for a fresh proof with edited digits. Use `preserve` to make the earlier theorem an actual premise. Use a negative judgment to establish a specific failure of the recovery guarantee. A receipt for one judgment cannot answer another.

## Rebuild a theorem under a new model

Start at the repository root with the [auditor dependencies](AUDIT.md#prepare-once). The optional analyzer proposes the rows. The recipient only needs the saved data, the chosen questions and the verifier.

```sh
work=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$work/frontend"
app=experiments/application
old="$app/registry/base/goal.json"
new="$app/registry/one/goal.json"
prior="$app/submissions/registry-ent-base/proof.ent"
bin/entalith-repair contracts/changes/registry-repair.ent --prepared "$work/frontend" \
  --expect "$new" --previous "$prior" --previous-expect "$old" --generate \
  --transport "$work/map.json"
python3 -m json.tool "$work/map.json"
```

The current witness is `01000010`. The matrix `columns` reconstructs an earlier input by setting bit 4 to zero. This keeps the three public bits. Row 3 in `equations` is all zeros because the corresponding earlier constraint reduces to `0 = 0` after substitution. Verify the proposed proof and ask the recipient to repeat it with independently acquired questions.

```sh
bin/entalith verify "$work/map.json" --expect "$new" --claim preserve \
  --previous-expect "$old" --bundle "$work/map.vproof"
bin/entalith audit "$work/map.vproof" --source "$work/map.json" --expect "$new" \
  --claim preserve --previous-expect "$old"
python3 -ISB experiments/application/connect.py --registry --transport "$work/map.json"
```

Look for `Preserved unique reading 010 at 811` in both reports. The last command uses this proof for the new model in the [separate measured table argument](../experiments/application/Storage.lean). It checks the entire table for all 256 inputs, subject to the stated collection assumptions. The proof of transport alone has no premise about an executable.

**Keep each packet with its own source.** The generator writes compact JSON. The [published proof](../contracts/changes/registry-map.json) has the same fields and values with different spacing. The source hash covers exact bytes. Trying the generated file against the published packet failed with `bundle differs from the supplied source` for both the join and the literal. Either send the original bytes or issue another packet from the saved file. [Goal hashes](AUDIT.md) use canonical JSON.

### What the verifier checks

Write the earlier equations as `A y = b` and the new ones as `A' x = b'`. Let `F y + u` and `F' x + u'` include both affine stages. The producer solves one system over GF(2) for matrices `D` and `C` and a shift `z`. It tries to keep the same coordinates and equation occurrences. Placing `z` last in the elimination order and setting its free bits to zero gives a linear map whenever one is available.

1. Reconstruct the old proof under today's definitions and policy. Check both independent goals, including their epochs, and require the same answer and output width.
2. Check a current witness. Check `A D = C A'` and `C b' + A z = b`. Thus **every** permitted current input `x` gives a permitted old input `D x + z`.
3. Check `F D = F'` and `F z + u = u'`. The old agreement now determines the new reading. Issue a fresh decision.

[The substitution theorem](../library/binary/Change.lean) applies to different input widths, equation counts and representations. With a known earlier guarantee, a map exists exactly when the new guarantee holds and the new reader’s unrestricted range fits inside the old one. See [the converse proof](SEMANTICS.md#exactly-when-a-substitution-exists). A failed search leaves open a direct proof or another relation. The [single-branch rule](../library/binary/Recode.lean) uses the same observation contract as a fresh proof. Multi-branch transfer and automatic discovery of general relations remain open.

Consider a bit that used to be `1` and is now stored inverted. The old question allows `y = 1` and reads `y`. The new one allows `x = 0` and reads `x + 1`. Both answers are `1`. Every linear map sends zero to zero, so a shift is essential. The verifier can use `y = x + 1`. Remove the shift and the proof fails.

The rule also compares the reading functions **outside** the feasible inputs. If the old reader always returns `1`, no substitution into that constant function gives `x + 1` for both bit values. A fresh proof still succeeds when `x = 0` is required. In this example `--transport` reports that current input `1` reads `0` when the equations are ignored, while the old output bit is always `1`. The input `1` violates the current equation. It rules out a map without refuting the actual guarantee.

On such a failure look for an output mask. It selects bits to combine by exclusive or. The earlier reader always gives one parity, and the displayed current input gives the other. The [producer](../repair/transport.py) probes zero and the unit inputs, whose images generate the affine range. The diagnosis is advisory. No transport file is written. Inspect the available direct proposal and verify it independently. [The finite comparison](VALIDATION.md#coverage-of-the-substitution-rule) checks the reported obstruction separately from the proof.

The [general lemmas](../library/Change.lean) separate coverage from existence. For a restriction the new set needs a witness. For an extension or partial overlap, one can transfer agreement over the covered cases and prove the extra cases separately. A many-to-one input map can suffice. Transferring a conflict instead requires two realizable, distinguishable readings. A smaller output type can collapse them.

For the [Join rotation](../contracts/changes/join-repair.ent), `D` is the identity. Every earlier equation has a unique matching occurrence. Both the coefficient row and its right-hand side must move together. [The permutation and factor lemmas](../library/binary/Change.lean) also explain why a particular combination can survive the replacement of an unused equation. They give no general equality of solution sets from the survival of that combination.

## Check several inputs against one map

**Development tools.** A valid `preserve` packet establishes the
reading. Two such packets can disagree about which earlier input a
particular record maps to. Continue with the same variables to ask for
one substitution sending current bytes `42` and `52` to earlier bytes
`4a` and `42` respectively. These are hexadecimal values. The commands
use bit strings starting at column zero.

```sh
bin/entalith-repair "$prior" --prepared "$work/frontend" --refresh \
  --expect "$new" --previous-expect "$old" --transport "$work/selected.json" \
  --map-input 01000010 01010010 --map-input 01001010 01000010
bin/entalith verify "$work/selected.json" --expect "$new" --claim preserve \
  --previous-expect "$old" --bundle "$work/selected.vproof"
bin/entalith-explain "$work/selected.vproof" --previous "$prior" \
  --expect "$new" --previous-expect "$old" --prove-pairs \
  --map-input 01000010 01010010 --map-input 01001010 01000010
```

The reader chooses the pairs independently. `entalith-explain` checks
the earlier proof, audits the transport, compares the exact earlier
source in both, then evaluates the *supplied* map on all the requested
inputs. The two matches span the one-dimensional feasible set in this
case. Repeat the last command with only the first pair. The report gives
an input outside that span. Change the last pair to
`--map-input 01001010 01010010`. The same proof remains `AUDITED` while
the new explanation returns `MISATTRIBUTED`. With `--prove-pairs`,
the derived observation changes from `ACCEPTED` to `REJECTED`.
That failure concerns the supplied map. A different substitution
can still fit the revised selection.

Each `--map-input CURRENT EARLIER` selects two feasible words on the
single branches of the two questions. Up to 256 pairs may be repeated
on the command line. The author can add `--review` before saving the
proposal. A failed joint search gives no transport and no substitute
answer. Two individually possible images of the same input can
already contradict each other. Longer lists can violate an
[affine relation](SEMANTICS.md#can-one-map-explain-several-records).

The [construction](../repair/transport.py) keeps the equation map
and current witness fixed while solving for all the images. The
[reader](../repair/correspondence.py) reports a direct calculation
and the dimension of the selected affine span. The explanation
itself always has `approved: false`. A preservation packet carries
the substitution. The recipient chooses the input pairs separately.
Evidence of an actual trace must come from the program.

### Prove the correspondence in Entalith

`--prove-pairs` asks for an additional ordinary observation proof.
The variable in that contract selects an odd number of the requested
pairs. Each branch tests either the current equations or some output
bits of the substitution. The proof requires zero difference on
**every** odd selection, including each individual pair. For the
example, the two branches have one equation each. Their answer is
`00000000`. The [mathematical argument](SEMANTICS.md#can-one-map-explain-several-records)
covers arbitrary widths. Constructing the finite question and relating
its bit positions to the selected files remain part of the reader's work.

With `--json` the `point_proof` field includes the generated `source`,
`question`, their digests and the separate verdict. Its `context` records
the review, policy, both question digests, earlier proof and transport
source digests, ordered pairs and transport packet digest (`null` for
a raw map). These fields help the reader compare files. They carry no
proof authority. Never use the derived observation alone to establish
preservation. Replay the transport and regenerate the question from
your own selections. Check the exact words and map rows. The proof
does not certify the rank reported in `coverage`.

The derivation needs 1–32 pairs, at
most 15 current input bits, and room for the resulting blocks in the
[observation limits](LANGUAGE.md#contract-grammar) of eight branches
and 256 normalized records. If it cannot fit or
disagrees with direct evaluation the command returns `UNRESOLVED`. It
never reports a direct calculation as a successful proof.

## Audit a loss

Keep the same `work` and `app` variables. Here the reviewer asks about the [case-folded literal](../experiments/application/registry/two/goal.json).

```sh
loss="$app/registry/two/goal.json"
bin/entalith-repair contracts/changes/registry-loss.ent --prepared "$work/frontend" \
  --expect "$loss" --previous "$prior" --previous-expect "$old" \
  --generate --counterexample "$work/pair.json"
python3 -m json.tool "$work/pair.json"
bin/entalith verify "$work/pair.json" --claim conflict --expect "$loss" --bundle "$work/pair.vproof"
bin/entalith audit "$work/pair.vproof" --source "$work/pair.json" --claim conflict --expect "$loss"
```

Look for `bit 0 used prior rows [4]` in the preview. [Trace this bit](../experiments/maintenance/DIAGNOSIS.md) to the fifth equation of the earlier proof. The two inputs give different values on its left side. No combination of current equations can distinguish them. Only the new conflict goes into the packet.

The inputs `01000010` and `01000110` satisfy the same retained conditions but read `010` and `110`. The positive statement requesting a unique `010` is false. The accepted statement is **Two permitted readings differ at 811**. To test the boundary, omit `--claim conflict` on audit. The packet must be refused against the ordinary question. A missing proof, unsupported request, stale binding or failed search never suffices for a negative verdict.

| Independent claim | Required evidence | Proved scope |
| --- | --- | --- |
| `different` | One permitted sample with a reading different from the requested answer | This particular answer fails |
| `conflict` | Two permitted samples with different readings, possibly on different branches | No answer is unique |
| `empty` | One combination deriving `0 = 1` for each branch in order | No permitted input exists |
| `preserve` | Earlier proof, current witness, two checked matrices and a shift | The selected unique answer holds under the current model |

[The decision type](../library/binary/Decision.lean) excludes proposed samples, combinations and proof terms. The [reader](../language/Change.lean) constructs the root before decoding the proof and supplies ground values to the same [kernel replay](../audit/Replay.lean). Evidence uses the original 16,384-byte source budget. Each observation uses the [existing schema and bounds](LANGUAGE.md). Goal digests below use canonical observation JSON.

- `entalith.obstruction/1` requires `format`, `goal_sha256`, `kind` and either `samples` or `contradictions`. A sample has a numeric `branch` ID and literal `input` and `reading` bits. A contradiction has `branch` and `mix`.
- `entalith.transport/1` requires `format`, `kind` equal to `preserve`, `goal_sha256`, `previous_goal_sha256`, `previous_source`, `witness`, `columns`, `equations` and `shift`. Embed the exact earlier contract as ASCII text. The witness has one bit per current input. The shift has one bit per earlier input. The two row arrays have one row per earlier input and equation respectively, with one bit per current input and equation respectively. No packet, file name or previous approval is a premise.

Use `--json` for the full model, derivation and checked prefix. For a session use `claim` and, when needed, `previous_expect` in the command object. Each change batch has a single selected judgment. The [packet envelope](AUDIT.md) binds the compound question (`entalith.change/1`), including any previous model. Select the claim on the command line separately from the observation JSON. The ordinary audit path compares the canonical packet after replay. `check` only checks types.

[The regression suite](../tests/test_change.py) compares finite decisions against direct enumeration, checks a change of input width, exercises packet substitutions and challenges a wrong prior proof, mapped rows, offsets and samples. Reproduce it with `python3 -ISB tests/test_change.py`.
