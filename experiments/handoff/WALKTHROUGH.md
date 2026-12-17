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
```

The two participants used the same host, instructions, pinned tools
and public cases. Three initially missing collector inputs were supplied
from the same revision before the runs. Both checked the final 326-file
kits for changes. The copies were separated by procedure, without
process isolation. These results do not establish blinding, elapsed
time saved, human usability or an advantage over a Lean editor.
