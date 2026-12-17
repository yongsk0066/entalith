# Can a different reader explain the change?

A fresh AI author and a separate AI reader used disjoint copies of
[the development snapshot](https://github.com/yongsk0066/entalith/tree/5274bd148eeaf0bd4c401b730a9ae86e16d12449).
The author saw the base proof, the source programs, questions and
collection tools. The reader chose the questions and made a written
prediction from a separate rebuild before receiving any new evidence.
Both checked all four changes against the original base in each domain.

The author inspected [one proposed edit](../../docs/REPAIR.md#keep-the-contract-and-revise-the-facts)
per change and selected the first option. No intermediate copying of
digits was required. Only two proofs, two conflict descriptions and
the four resulting packets were delivered. The reader audited each
in a fresh process and checked the actual measured inputs.

| Edit | Why the old proof was refused | What the reader recovered |
| --- | --- | --- |
| Join rotation | Expected epoch 802, received 801 | 16 possible inputs, all read `1000`. For witness `e91` the stored bytes were `06 0e` |
| Join erasure | Expected epoch 803, received 801 | 32 inputs. `035` and `071` both return `06 03` and read `1010` and `1000` |
| Literal bit reversal | Equation 0 differs from the goal | `42` and `52` both read `010`. The earlier witness `4a` violates the new row 3 |
| Literal uppercase | Equation count differs from the goal | Four inputs. `42` and `62` return `4262274227000000` and read `010` and `110` |

Input indices and observed bytes here are hexadecimal. Bit strings
start at column zero. An epoch mismatch says that the old evidence
belongs to another request. It cannot decide whether the new data
still determines the answer.

## Challenge the same packet

Crossing the source, question and judgment one at a time gave twelve
refusals. The reader then tested two explanations of each loss while
holding the old proof, current goal and both inputs fixed.

| Domain | Different output bit | Earlier rows used and necessary | Row separating the pair | Incorrect explanation |
| --- | ---: | --- | ---: | ---: |
| Join | 2 | 2, 6 | 6 | 2 |
| Literal | 0 | 4 | 4 | 5 |

Row 2 in the join is particularly instructive. Every proof of the old
bit needs that row, yet both inputs agree on it. The two false
attributions returned `MISATTRIBUTED` with an `AUDITED` conflict.
The two correct explanations returned `EXPLAINED`. The explanation
itself has no approval authority.

## What the author no longer supplies

The 0.9.0 comparison command refused the unedited proof as the new
model in all four cases. It required an independently matching
declaration first. To give it the same starting information, a
[small external script](authoring.py) edits those exact layouts. It
copies the equations from the selected question, changes the epoch
where needed and shortens the old combinations to fit deleted rows.
The two join questions changed four and two row positions and the
epoch. The two literal questions changed seven and three positions.
These counts compare by index, so moving a row can affect several
positions.

The earlier generator with that script and the new `--refresh` route
produced byte-identical sources or pairs, packets and matching
canonical issue and audit replies for all four changes. Both use
separate verification. The new route takes the saved proof and two
questions directly. The author can review a single proposal without
preparing another declaration. The comparison measures required
inputs, with no estimate of keystrokes or time saved.

From a trusted checkout with the 0.9.0 commit available locally,
run the earlier generator and issuer with the current recipient.

```sh
work=$(mktemp -d)
mkdir "$work/prior"
git archive 6e04511a582b9576d052da63bcd96ec3515e001c | tar -xf - -C "$work/prior"
"$work/prior/bin/entalith-lsp" prepare --prepared "$work/earlier"
python3 -ISBu experiments/handoff/authoring.py --prior "$work/prior" --prepared "$work/earlier"
```

## What happens if one equation changes?

The [row test](../../tests/test_handoff.py) starts from the two public
bases. It keeps the epoch, answer and reader fixed. For each equation
it makes two independent edits, removing the occurrence or inserting
a second copy next to it. These are edits of the declared model.
They do not claim that another execution produced those observations.

| Base | Deleted rows that keep the answer | Deleted rows that allow two readings | Duplications that keep the answer |
| --- | --- | --- | ---: |
| Join | None | 0 through 7 | 8 |
| Literal | 0 through 3 | 4 through 6 | 7 |

Before asking for a proposal, the test enumerates the changed model
and compares **each output bit** with the [deletion criterion](../../docs/SEMANTICS.md#which-prior-premise-did-a-conflict-lose).
The old submission failed on all 30 new questions, even where the
answer survived. The test ran `--refresh --review` without telling
the generator which result to expect. All 19 repaired contracts and
11 conflicts passed fresh issue and independent packet audit.

## Check the record

[Recorded fields](workflow.json) retain the bindings, refusal reasons
and SHA-256 of each complete canonical JSON reply. No command paths
or timing comparisons are needed. From a trusted development checkout,
[rebuild both observations](BUILDERS.md) and run the script. It
mechanically repeats the recorded first choices and checks all 28
responses. Use the [manual CLI](../../docs/REPAIR.md) to inspect
and challenge a proposal yourself.

```sh
work=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$work/front"
python3 -ISBu experiments/handoff/workflow.py --prepared "$work/front"
python3 -ISBu tests/test_handoff.py --prepared "$work/front" Handoff.test_each_observation_row
```

The two participants used the same host, instructions, pinned tools
and public cases. Three initially missing collector inputs were supplied
from the same revision before the runs. Both checked the final 326-file
kits for changes. The copies were separated by procedure, without
process isolation. These results do not establish blinding, elapsed
time saved, human usability or an advantage over a Lean editor.
