# Can we stop after the first witness?

A reader sees a value of 20. One explanation carries the public byte `00`. Two more explanations are waiting, one of them carrying `11`. A reviewer wants to know whether **every feasible explanation carries `00`**. Stopping after one successful call would leave the question open.

The [reviewer's file](../goals/sampling/reader.json) fixes these three alternatives. A candidate is feasible if the selected Wasm function returns a value in the observed band. The first two calls return 20. The third returns 24.

| Candidate | Branch | Inputs in whole codes | Ideal readings in quarters | Public byte |
| --- | --- | --- | --- | --- |
| 1 | A | 10, 10 | 40, 40 | `00` |
| 2 | B | 9, 10 | 37, 40 | `00` |
| 3 | B | 12, 12 | 48, 48 | `11` |

The author can leave candidate 2 pending once the proof rules out candidate 3. Even if candidate 2 survives, it gives the same public answer.

## Verify and hand off

[Install Lean once](AUDIT.md#prepare-once) and start in the checkout root. Extract the 68-byte example from the [independent Lean reference](../experiments/sampling/Reference.lean). The [build experiment](../experiments/sampling/README.md#rebuild-the-programs) can reproduce it from Rust. The verifier reads the bytes as data.

```sh
work=$(mktemp -d)
python3 -ISB experiments/sampling/fixtures.py "$work/pair.wasm"
goal=goals/sampling/reader.json
bin/entalith verify contracts/sampling/early.ent --expect "$goal" \
  --artifact "$work/pair.wasm" --bundle "$work/early.vproof"
bin/entalith audit "$work/early.vproof" --expect "$goal"
```

Expect `ACCEPTED` and then `AUDITED`. The second command needs only the packet, the reviewer's own goal and a matching trusted installation. To compare an external source and binary as well, run this version of the audit.

```sh
bin/entalith audit "$work/early.vproof" --expect "$goal" \
  --source contracts/sampling/early.ent --artifact "$work/pair.wasm"
```

An independent recipient should obtain the expected digest and the candidate table from the intended application. A proof under a supplied list cannot establish that the list includes every physical possibility.

## Read a schedule

Compare the [paused proof](../contracts/sampling/paused.ent) with the [early success](../contracts/sampling/early.ent). The first command below should exit 2. The second prints the candidate and job previews, with no approval.

```sh
bin/entalith explain contracts/sampling/paused.ent --expect "$goal" --artifact "$work/pair.wasm"
bin/entalith analyze contracts/sampling/early.ent --expect "$goal" --artifact "$work/pair.wasm"
```

The author first splits the ordered population after candidate 1 and supplies its actual return. Each reservation spends one credit. A cancellation retires the ticket and leaves its region intact.

```text
  take 3 at 17 owner 9 head 2;
  cancel 3 at 17 owner 9 head 2;
  pause at 17;
  resume at 17;
  take 4 at 17 owner 9 head 2;
  narrow 4 at 17 owner 9 head 2 keep 2;
```

At the pause, three of six credits remain. The witness list contains 1 and the queue contains the group [2, 3]. The proof of coverage passes. The final `resolve` step stays open because the queue still permits `11`. Taking the same region again issues ticket 4 even though the owner has not changed. Trying to return ticket 3 now fails.

`narrow` excludes candidate 3 because its error interval and the band share no even return in half codes. The required list after `keep` is exactly the survivors in their original order. A possible rival cannot be dropped by omitting its ID. The lower set now contains 1, and the upper set contains 1 and 2. The upper set has one byte and the lower set supplies existence. Two credits remain.

| Application | Claim the kernel checks | Example failure |
| --- | --- | --- |
| `calibrate(frame)` | The bytes implement the sampler. The band, all IDs and every reading are admissible | A tap lies outside 0–255 or the rounding instruction changes |
| `dispatch(jobs)` | The schedule runs from its initial state without refusal | A cancelled ticket returns or a retained ID is missing |
| `cover(measured, path)` | Witnesses are feasible and every feasible world is witnessed or pending | The required calibration proof is missing |
| `resolve(bounds)` | No ticket is live and the two bounds force the requested decision | A possible rival keeps the result open. Two witnessed bytes refute uniqueness |
| `exclude(measured)` | An alternative direct proof checks exact feasibility across the list | A rival returns inside the band |

[Inspect the semantics](SEMANTICS.md#numerical-and-temporal-extensions) for the units and the two-way execution proof. The checker [recovers the arithmetic](SEMANTICS.md#from-bytes-to-possible-worlds) from the decoded instructions. It can handle a different addition order or a wider mask. For example, clearing only the low bit works because x + y + 1 is at most 511. A build containing an extra `i32.xor` falls outside the supported fragment, even with operand zero.

The ideal readings justify safe elimination. Among calibrated candidates, actual inputs and the observed band determine membership. Changing only the ideal can change the usefulness of a summary while leaving all actual calls unchanged.

## Change the evidence or the question

Run the two other proofs under the original reviewer input.

```sh
bin/entalith verify contracts/sampling/complete.ent contracts/sampling/direct.ent \
  --expect "$goal" --artifact "$work/pair.wasm"
```

The first spends all six credits and empties the queue. The second uses direct exclusion with no schedule. All three proofs have the same root type. Credits constrain the scheduled evidence and identify the review input. The root itself says nothing about how many jobs an author performed. For budget review, inspect the route as well. The CLI prints `scheduled, reservations 4/6` on the early proof. In JSON, `sampling.route` is `scheduled` or `direct`. `budget` is the reviewer's limit and `charges` counts reservations, including cancelled or outstanding work. Direct exclusion has `null` charges. A reviewer requiring a schedule should check the route on the audited report.

One reservation can cover a whole group. The proof checker recomputes exact membership for a `prune` and checks the retained list for a `narrow`. A smaller reservation count gives no guarantee of cheaper replay.

| Source | Independent file | Expected result | Reason |
| --- | --- | --- | --- |
| [paused](../contracts/sampling/paused.ent) | [reader](../goals/sampling/reader.json) | `OPEN` | Candidate 3 can still compete at line 18 |
| [refuted](../contracts/sampling/refuted.ent) | [refuted](../goals/sampling/refuted.json) | `REJECTED` | At the same pause, witness 1 rules out inconsistency |
| [complete](../contracts/sampling/complete.ent) | [reader](../goals/sampling/reader.json) | `ACCEPTED` | Two witnesses for `00` and an exact exclusion |
| [early](../contracts/sampling/early.ent) | [reader](../goals/sampling/reader.json) | `ACCEPTED` | Witness 1 and pending candidate 2 both give `00` |
| [direct](../contracts/sampling/direct.ent) | [reader](../goals/sampling/reader.json) | `ACCEPTED` | A direct proof excludes every other byte |
| [conflict](../contracts/sampling/conflict.ent) | [wide](../goals/sampling/wide.json) | `ACCEPTED` | At exposure 18 the band includes 24, giving witnesses for `00` and `11` |
| [empty](../contracts/sampling/empty.ent) | [empty](../goals/sampling/empty.json) | `ACCEPTED` | No candidate can return 2. The requested result is inconsistency |
| [loose](../contracts/sampling/loose.ent) | [loose](../goals/sampling/loose.json) | `OPEN` | The symmetric error interval retains a possible rival at line 21 |
| [directed](../contracts/sampling/directed.ent) | [loose](../goals/sampling/loose.json) | `ACCEPTED` | The narrower lower error bound excludes the rival |
| [stale](../contracts/sampling/stale.ent) | [wide](../goals/sampling/wide.json) | `REJECTED` | The ticket returned at line 25 belongs to another exposure |

`ACCEPTED` refers to the stated proposition. A proof of conflict or inconsistency cannot certify a unique byte. An unresolved candidate alone cannot establish a conflict. Compare `paused` and `refuted` to see how a single witness rules out one request while leaving another open. To compare the last two bounds, use the same goal for both commands. The first intentionally exits 2.

```sh
bin/entalith explain contracts/sampling/loose.ent --expect goals/sampling/loose.json \
  --artifact "$work/pair.wasm"
bin/entalith explain contracts/sampling/directed.ent --expect goals/sampling/loose.json \
  --artifact "$work/pair.wasm"
```

Try widening the observation in a copy of `directed.ent` from `band 20 20` to `band 19 21`. In a copy of `loose.json` select `"observed": [19, 21]`. The only even return inside either band is 20. The same `keep 2;` succeeds. Adding 3 to the list fails. With `using symmetric` the retained list must include 3 and the decision stays open. The [return spacing study](../experiments/sampling/README.md#what-if-only-the-endpoints-change) explains the difference.

If an existing `narrow` event names the wrong survivors, try [repairing that list in place](REPAIR.md#repair-one-narrowing-step). The preview keeps the selected screen, credits and reservations and checks all later events.

## Ask for a draft

The [optional producer](../bin/entalith-search) can run a search for a new goal. Its output is ordinary source. Stop after two reservations, inspect the new file, then pass it to another invocation. Use a new output path each time.

```sh
bin/entalith-search --expect "$goal" --artifact "$work/pair.wasm" \
  --owner 7 --limit 2 --output "$work/stopped.ent" --json
bin/entalith-search --expect "$goal" --artifact "$work/pair.wasm" \
  --owner 9 --resume "$work/stopped.ent" --output "$work/resumed.ent" --json
bin/entalith verify "$work/resumed.ent" --expect "$goal" --artifact "$work/pair.wasm"
```

The first draft records a split, the witness and a pause. Resumption checks the input and replays the saved events, then narrows the rest. The two invocations report `calls` of `[[1,20]]` and `[]` respectively. These are new calls to the decoded evaluator by the producer. Both drafts say `approved: false`. The verifier independently checks the returned value and the exclusions.

Choose `--strategy early` (default), `complete` or `direct`. Early search selects `--screen directed` by default. If the first candidate in a group cannot pass the screen, the producer filters the group before splitting it. Otherwise it seeks a first witness and then tries to narrow remaining groups. It can stop as soon as the bounds establish or refute the request. This heuristic does not minimize the number of jobs.

Complete search splits groups and tests each singleton while credits remain. With the reader's alternatives and zero credits, an empty schedule leaves `unique 00` open. Trying to reserve a job fails. Direct exclusion uses neither a schedule nor a screening bound, so the same zero-credit policy allows a direct proof.

A resumed schedule inherits its bound. The saved source records the candidates and events. It carries no authenticated process state or digest of a previous binary. The producer checks the supplied file against the current goal and replays the events with the current inputs. `--limit` accepts 0–64 new reservations per invocation, capped by the remaining credits. The [124-event limit](LANGUAGE.md#prove-a-decision-from-sampled-data) applies to the full saved and resumed history.

A draft can be open or contradict the requested answer. Review the generated text before relying on a fresh verification. The [sensor trial](../experiments/sampling/README.md#transfer-to-a-sensor) changes the export, observations, IDs, owners and answer without registering any new rule.

See the [grammar](LANGUAGE.md#contract-grammar), [editor workflow](EDITOR.md#inspect-a-schedule) and [precision comparison](../experiments/sampling/README.md#how-many-confirmations-are-lost).
