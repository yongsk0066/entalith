# Repeat the machine comparisons after the pilot

Translating earlier combinations beat rebuilding in three of five rounds for each repair, both times. On the two losses the first four wins out of five each fell to two and three. The earlier gains on losses did not repeat. Keep the choice explicit.

The [original comparison](../COSTS.md) uses the two public 0.8 programs. After the [independent trial](../PILOT.md) the advisory service began [tracing a conflict](../DIAGNOSIS.md) to a row of a previous proof. Repeat the same machine tasks with that change. The four pairs of participants did not repeat any tasks. No participant times have been replaced.

## What stayed fixed

Start from the [study checkout](https://github.com/yongsk0066/entalith/tree/88cbefcdba8c2b9b89bc4481776e109efc6b73ab) and take [the comparison](https://github.com/yongsk0066/entalith/blob/4b819947c410a3cc4c235047c07ee67a63b0d014/repair/change.py) and [service](https://github.com/yongsk0066/entalith/blob/4b819947c410a3cc4c235047c07ee67a63b0d014/repair/service.py) from the follow-up. Both runs used the same verifier, edited programs, releases, Neovim version, machine and protocol. The later explanation appears only for an applicable pair in a comparison with generation enabled. It has no place in a proof packet.

The [checker](../followup.py) compares 100 [repair and loss runs](repairs.jsonl), 20 [theorem comparisons](transfers.jsonl) and 100 [scripted feedback runs](feedback.jsonl) against the earlier series. It checks every task, selected goal, review, transmitted source and packet hash when present, endpoint and stale rejection reason. It also checks the [setup](setup.json), timestamps, per-phase accounting, [80 warm previews](phases.jsonl) and output identities. These were separate time intervals on one machine. A change in elapsed time between runs cannot identify the effect of a single diagnostic.

## Differences within each run

Subtract the reference time from the route time in each round, then take the median of those five differences. A win means less time through receipt. The [protocol](../PROTOCOL.md#independent-machine-controls) requires a negative median and at least four wins in the specific workload. Apply it to each run separately. The comparison with `previous` omits losses because 0.8 checked a supplied pair while 0.9 proved a conflict. In the [editor comparisons](../COSTS.md#five-paths-through-the-same-edits) every loss uses the same pair-checking endpoint. A `registry` row concerns the Rust literal.

| Program | Edit | Route vs reference | First Δ ms | Wins | Repeat Δ ms | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| join | repair | translate vs rebuild | -292.0 | 3/5 | -216.1 | 3/5 |
| join | loss | translate vs rebuild | -98.3 | 4/5 | +91.9 | 2/5 |
| registry | repair | translate vs rebuild | -242.7 | 3/5 | -818.3 | 3/5 |
| registry | loss | translate vs rebuild | -72.4 | 4/5 | -3371.1 | 3/5 |
| join | repair | witness vs rebuild | +207.2 | 1/5 | +133.1 | 2/5 |
| join | loss | witness vs rebuild | -22.1 | 3/5 | +556.5 | 2/5 |
| registry | repair | witness vs rebuild | +51.4 | 2/5 | -1497.3 | 4/5 |
| registry | loss | witness vs rebuild | -40.1 | 3/5 | -506.7 | 4/5 |
| join | repair | fallback vs rebuild | -19.4 | 3/5 | +1946.9 | 2/5 |
| join | loss | fallback vs rebuild | +254.3 | 1/5 | -159.6 | 3/5 |
| registry | repair | fallback vs rebuild | +671.6 | 1/5 | -839.8 | 4/5 |
| registry | loss | fallback vs rebuild | +455.0 | 0/5 | -1712.9 | 3/5 |
| join | repair | rebuild vs previous | +233.7 | 2/5 | +484.2 | 2/5 |
| registry | repair | rebuild vs previous | -223.5 | 3/5 | +1183.1 | 1/5 |
| join | repair | transport vs translate | +2371.1 | 0/5 | +2667.0 | 0/5 |
| registry | repair | transport vs translate | +1615.0 | 0/5 | +2091.0 | 0/5 |
| join | repair | ent vs lean | +4649.8 | 0/5 | +5391.1 | 0/5 |
| join | loss | ent vs lean | +1420.7 | 0/5 | +1552.3 | 0/5 |
| registry | repair | ent vs lean | +5041.1 | 0/5 | +4764.7 | 0/5 |
| registry | loss | ent vs lean | +1346.2 | 0/5 | +1409.8 | 0/5 |
| join | repair | lean-editor vs lean | +876.0 | 1/5 | +942.9 | 0/5 |
| join | loss | lean-editor vs lean | +665.5 | 0/5 | +633.1 | 0/5 |
| registry | repair | lean-editor vs lean | +997.9 | 0/5 | +394.3 | 2/5 |
| registry | loss | lean-editor vs lean | +544.3 | 0/5 | +241.5 | 0/5 |
| join | repair | ent-editor vs ent | +1078.3 | 1/5 | +1028.8 | 0/5 |
| join | loss | ent-editor vs ent | +906.0 | 0/5 | +926.5 | 1/5 |
| registry | repair | ent-editor vs ent | +1395.4 | 0/5 | +985.8 | 1/5 |
| registry | loss | ent-editor vs ent | +855.2 | 0/5 | +834.8 | 0/5 |
| join | repair | ent-generate vs ent-editor | +96.3 | 2/5 | +606.9 | 2/5 |
| join | loss | ent-generate vs ent-editor | +14.8 | 2/5 | +16.4 | 2/5 |
| registry | repair | ent-generate vs ent-editor | -268.5 | 3/5 | -616.7 | 3/5 |
| registry | loss | ent-generate vs ent-editor | +69.1 | 1/5 | +275.8 | 2/5 |

## Where the apparent savings came from

In these rows every route and its reference ran the same stale check and completed the same verification and audit obligations. Sum the differences in seconds across all four tasks and five rounds for each run. **Producer** includes preview, any selection and a discarded request if present. The other timed sections include separate invocations of the verifier. Small unlisted costs include input and output copying and measurement overhead. **Largest gain** shows the most favorable single pair. Negative numbers favor the listed route.

| Run | Route vs rebuild | Wins | Total s | Stale s | Producer s | Issue s | Receipt s | Largest gain s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| first | translate | 14/20 | -6.403 | -3.183 | -0.475 | -2.742 | +0.001 | -5.735 |
| first | witness | 9/20 | -10.378 | -2.108 | -0.425 | -5.615 | -2.227 | -8.771 |
| first | fallback | 5/20 | +0.670 | -2.392 | +7.269 | -3.704 | -0.502 | -5.750 |
| repeat | translate | 11/20 | -15.218 | -4.639 | -1.120 | -5.125 | -4.337 | -9.355 |
| repeat | witness | 12/20 | -9.935 | -7.168 | -1.124 | -4.615 | +2.970 | -6.424 |
| repeat | fallback | 12/20 | -17.722 | -13.181 | +7.143 | -8.551 | -3.149 | -9.411 |

One join repair accounts for 9.355 s of the 15.218 s difference for translation in the repeat. The producer accounts for 1.120 s across all 20 comparisons. Consider `fallback`, which deliberately does extra work with a mismatched earlier question before rebuilding. The producer spent 7.269 s and 7.143 s more in the two runs. Yet total time in the second run appears 17.722 s cheaper. The stale check, issuance and receipt moved together, even though the final evidence was identical to rebuilding in every pair. Keep the unfavorable pairs and all phases. The aggregate cannot establish a benefit from a discarded request.

Replaying the earlier theorem cost more than translating rows in all ten matched repairs again. The median extra cost was 2.667 s on the join and 2.091 s on the literal. The 0.9 rebuild route lost three and four of five comparisons with the previous release. The median one-minute load reading at the start of the 100 repair and loss runs rose from 5.925 to 9.805. No individual run isolates the cause.

On the scripted edits, direct Lean CLI finished sooner than explicit Entalith CLI in all 20 comparisons in each series. Generation beat ordinary Entalith editor feedback in nine of 20 comparisons in the repeat, after eight of 20 originally. Charging setup once, the generated editor path cost 60.642 s more on joins and 59.721 s more on literals than the Lean editor path through five rounds. These are costs of processing supplied solutions and edits. The [participant comparison](../PILOT.md) charges creating and explaining an answer.

The median warm translation request took 17.40 ms, with a median 76.3% spent on input capture and freshness checks. The corresponding first values were 16.19 ms and 76.6%. The new trace is included in the total when applicable. The phase measurements do not isolate its duration.

## Reproduce the comparison

Run from the repository root. The full report adds the two route tables, scripted feedback, cumulative difference including setup and the warm preview breakdown for this repetition.

```sh
python3 -ISB experiments/maintenance/followup.py --check --full
```

For new runs, use [the same collection commands](../COSTS.md#repeat-the-comparisons) and fresh destinations. The first set of eight fresh command pairs uses only the verifier, which was unchanged. Its original [measurements](../versions.jsonl) remain separate.
