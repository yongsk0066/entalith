# Follow a proof through an edit

A board reports two internal flags. Two files read those flags differently. If the board changes, can a reviewer tell which answer needs new evidence? [Try it with the public commands](../../docs/PROJECTS.md). The [predictions](PROTOCOL.md) and [procedure for the next application](AUTHORING.md) precede the implementation.

**Result.** Both consumers use the same checked projection. The heartbeat is independent. In 31 comparisons every affected set matched its prediction. The checker still inspected all 124 module instances, including **71 unchanged instances**. An independent reconstruction without saved calculations returned the same decisions, first failures, reports and successful packets. A failed root never issued a project packet.

## Repair one consumer

In the original [source](../../contracts/board/Board.ent), the first projection reads the parity of four bits. The first pair disagrees and the second pair agrees. Every feasible word therefore gives one. The second projection reads the inverted parity of the last pair, also one. A witness exists. Both `1000` and `0100` work. [Alarm](../../contracts/board/Alarm.ent) and [Service](../../contracts/board/Service.ent) import the resulting `Raw` proof at epoch 42, then prove different observations.

Change `1111` to `1110` in the first projection. Change the model in **both** independent consumer questions to match. Leave the demanded answers alone.

| Check | Board | Alarm | Service | Pulse | Packet |
| --- | --- | --- | --- | --- | --- |
| Original | 11 | 1 | 0 | 1 | All three roots |
| Changed projection | Open | Missing proof | Missing proof | 1 | None |
| Supply a direct service certificate | Open | Missing proof | 0 | 1 | None |
| Independently select just the revised service | Outside | Outside | 0 | Outside | Service only |

Board's first unresolved row is at line 14. The stored witness for the old projection cannot restore it. `1000` and `1011` both satisfy the equations and give different alarms. A change in the last pair leaves its parity fixed, so [a direct observation certificate](../../contracts/repaired/Service.ent) still proves the inverted second flag is zero. The [comparison](matrix.py) checks that the repaired module, including its evidence, is identical before and after the reviewer narrows the selection. It checks the heartbeat against the original report. This repair exercise supplements the predeclared comparisons.

**Independent proof.** [Fork.lean](Fork.lean) imports only the observation library. For any proved projection and any list of views, the single-branch contracts hold exactly when each view maps the fixed projection to its claimed output. The reverse implication supplies a proof. The forward implication uses the existence witness in `Raw`. For the edited model it proves that no projection value and no alarm value meet their claims. It proves the surviving service claim directly. [Replay](Replay.lean) checks [thirteen theorem roots](proofs.json) with 2,033 reachable declarations, four externally decoded goal types and twelve deliberately wrong applications. Only `propext` and `Quot.sound` appear in the axiom report.

**Inference control.** [Compare elimination to enumeration](proofs.py). Exhaust all 512 pairs of two-bit equations, right-hand sides, single projection rows and offsets. Enumeration finds 168 inconsistent systems, 78 ambiguous projections and 266 fixed projections. Add 96 constructed 32-input cases at the row bounds, evenly split between those outcomes. [The Lean probe](Oracle.lean) tries 17,980 small and 192 wide proposals. The reported calculation or first open premise always agrees with construction without a proposal. An alternate valid witness can prove the same judgment. It must be written explicitly if it differs from the canonical proposal. These finite controls test the producer. The library theorem checks the evidence used for a proof.

## When do the answers recover the shared fact?

Take a nonempty list of questions about the same source. Each question applies a view to the projection and asks for a specific answer. Suppose any two different projection values differ under at least one view. [`sharing_iff`](Fork.lean) proves that the following two requirements are equivalent.

1. Each single-branch contract holds at its requested answer.
2. Some `Raw` projection holds and its value gives all requested answers under their views.

For the first implication, one contract supplies a feasible assignment. Encode its projection in bits. Every other feasible assignment has the same readings by the independent contracts. The separation condition forces all their projections to be equal. The opposite implication uses the shared proof at each view.

The theorem applies at any input width. `boardViews` proves separation for the alarm and service maps. The service reading determines the second flag, and the alarm parity then determines the first. `fieldViews` proves separation for two single-coordinate views like those in the [checksum study](../checksum/README.md#recover-two-fields). A service reading alone loses that guarantee. On the edited board `alternateService` proves the remaining contract while `lostProjection` rules out every shared value. These results concern the truth of single-branch claims. They do not imply that the solver can construct every true proof.

## Check the predictions

[The matrix](changes.json) records one row per [edit](cases.py). Compare a shared kernel with the original packet offered, the same kernel strategy without proposals and a fresh kernel per file with expanded proofs. Each graph starts empty. Compare canonical reports including error locations, typed steps, declarations, assumptions and incoming edges. A change to a report's statement, derivation or ability to prove the result counts toward the affected set. Changing a span alone does not. The table below selects examples from that record. Each initial names one of Board, Alarm, Service and Pulse.

| Edit | Affected | First break or retained evidence |
| --- | --- | --- |
| Repeat, add a comment, change line endings or indentation | None | Same evidence at fresh locations |
| Change the alarm view and the independent question | A | Both uses of the projection still check |
| Change only the alarm source | A | Alarm line 10, observation row 0 |
| Change Board's own view | B | Same public projection, same consumer proofs |
| Replace the inferred projection with another witness | B A S | Same statement, new evidence on both edges |
| Change a witness or row combination incorrectly | B A S | Board lines 15 or 17, both uses follow that failure |
| Replace branch 3 with 30 and keep the answer | A | Alarm line 13, different projection type |
| Change only Board's epoch | B A S | Alarm line 13 requests 42, Board line 14 supplies 43 |
| Change all affected epochs | B A S | Heartbeat projection is still reusable |
| Reverse two slots after adding a branch | A | Alarm line 23, a proof for the wrong branch |
| Re-export through Alarm, then break Board | B A S | Service points through Alarm to Board's failed witness |

All 11 successful variants survived a new build, both with the embedded sources and with an external source comparison. All 30 changes refused the original packet under the currently selected sources or goals. The unchanged case accepts it. There were zero missed and zero excess invalidations on the table's definition. These results describe **impact after checking**. They do not authorize skipping a file. [Separate command tests](../../tests/test_projects.py) cover malformed manifests, duplicate keys, file selection, a 16-module relay and eight named exports that display the same bit. Another test imports the same claim name from **two providers** into one contract. Their possible inputs yield opposite flag pairs. Enumerating all four one-bit linear views, both biases and both demanded answers gives four approvals and twelve refusals. The proposal and inline paths agree on all sixteen.

## Count what actually ran

On the original graph four complete dependency traversals requested 6,360 declarations. A fresh kernel per file replayed all of them. The [shared kernel](../../audit/Replay.lean) replayed 1,590 different declarations, checked ten different step terms and used two previously checked steps by reference. It still checked the type at both uses, each Boolean side condition and the final goals. When the alarm calculation became identical to the service calculation, the counts became eight terms and four references. Local kernel names never leave the graph.

The `requested` and `replayed` counters include work done before a failed module. The `declarations`, `proofs` and `references` counters describe committed state. In the wrong-witness case the checker replayed 3,180 declarations, discarded the first failed extension and retained only the 1,590 declarations of the independent heartbeat. A smaller count on a failure can also mean it stopped before building a term.

On a repeat, `--reuse` validates both `Board.reading` and `Pulse.tick` and avoids constructing their canonical solution and row combinations. It recomputes the pivot basis. On a board epoch change only `Pulse.tick` survives. Read the [validation rules](../../docs/REUSE.md#recheck-a-project) before interpreting these counters. No cached decision, elaborated syntax, prior kernel or previous lookup is used across edits.

## Change the review

[Nine controls](reviews.json) use [separately constructed reviews](reviews.py). The original packet fails all nine. The verifier and policy are always selected independently of the packet.

| Edit | Calculation proposals | Result |
| --- | --- | --- |
| Change the sampling limit | Both | Same graph and selected dependencies |
| Register an unrelated driver and theorem | Both | The driver accepts 4 and rejects 16. The contract accepts `small` and rejects `unknown` |
| Select the same project driver under a new module name | Neither | Same graph, new driver identity |
| Reverse equality in the epoch check | Neither | Same names, new definitions and derivations, valid proof |
| Compare the witness epoch to the branch instead | Neither | All four modules fail |
| Add an indirect axiom under an unchanged theorem signature | Neither | Policy names the hidden axiom |
| Remove permission for `Quot.sound` | Neither | Policy refuses its transitive use |
| Remove a selected dependency | No build | Missing source |
| Select the wrong compiler revision | No build | Installation refused |

The addition extends the [trusted profile list](../../review/profiles.toml) with a [number check](SpareMain.lean) in a temporary installation. It uses the same name and schema lookup as the observation driver. A separate challenge exercises the [new theorem](Spare.lean) through `import reviewed`. The addition changes two registrations and adds two Lean modules. It needs no change to Core or the launcher. It supplies no general source syntax for the new judgment. [Other controls](../../tests/test_projects.py) reject an unregistered name, an incompatible schema or a mismatch with the actual library or goal declaration.

For the runnable cases, copy the new inventory over the previous recipes too. Even when the proposal passes the numeric checks, fresh evidence under the altered definitions or policy still fails where required. Separately [interleave edits](boundaries.py) in the other interpretations between two project checks. The [25 controls](boundaries.json) compare against cold aggregate results and refuse earlier evidence on all 22 changed bindings. They earn no cross-profile proof reuse.

## Measure the entry points

[The census](entries.py) compares actual module sets in a private build. The aggregate and isolated observation drivers agree on 63 reports, including 10 approvals with identical packets, 2 type checks, 9 open proofs, 29 refusals and 13 invalid submissions. The project census uses five graphs including a replacement proof and a broken relay. The [full lists](entries.json) preserve the module names.

| Driver | Staged | Loaded imports | Semantic environment | Linked | Sampling edit | Disjoint addition | Shared edit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `language.Main` | 52 | 51 | 12 | 52 | 5 | 0 | 10 |
| `language.ObservationMain` | 26 | 25 | 12 | 26 | 0 | 0 | 7 |
| `language.ProjectMain` | 28 | 27 | 12 | 28 | 0 | 0 | 9 |

Staged sources and linked initialization symbols include the driver. Imported modules exclude it. The semantic environment is the separately imported mathematical library. All columns exclude Lean's own toolchain. The last three columns count imports actually rebuilt when unchanged products from a known private build are available. The driver always runs from source in that control. A production session closes on a lock change. The linked executables and cross-review product transfers are experiments. The [standalone decoder](../session/README.md#independent-goal-bytes) and [reference types](../../tests/Reference.lean) give separate checks of goal interpretation.

## Time the edit sequence

Use the [paired protocol](PROTOCOL.md) on one Apple M2 Max with macOS 27.3 and Python 3.15.3. The [measurement](measure.py) rotates ten paths in five rounds. Begin with the original. Reformat Board, change the alarm view, break the epoch binding, replace the proof, advance all relevant epochs and restore the original. Each change is relative to the declared base. Six packets per issuing path per round must match the independent baseline byte for byte. The stale edit must issue none.

- `fresh` starts a public verification per edit. `session` keeps compiler products between edits. `previous` adds the original packet as a proposal after the first reply, including the cost to read and validate it.
- `inline` uses a fresh kernel per file. `declarations` shares only replayed declarations. `terms` shares proved expressions too. These three controls use the same internal session API, without a previous packet. Their `batch-` counterparts know the entire sequence at the outset and use a single invocation. No graph inherits another's terms.
- `recipient` measures one public audit of the original, including a source build and comparison against the independently supplied project. It has no session or proposed calculations. It is a single audit, outside the seven-request ranking.

Start the clock after preparing fixture files and reference bytes. Include file capture, verification, issuance, storage and comparison. Public commands include command startup. For internal controls, preparation runs from entry to the control through request capture and staging until driver invocation. It is a subset of total time. For public commands it remains included in the totals. [Raw records](performance.jsonl) include every cumulative reply time. Each pair of values below is median / nearest-rank p95 across five trials. Here p95 is the largest observed value. Peak resident sizes are separate OS high-water marks for the trial parent and waited-for children. They are neither a sum nor a measure of simultaneous whole-system usage.

### Totals and memory

| Path | Total s | Prepare s | Parent MiB | Children MiB |
| --- | ---: | ---: | ---: | ---: |
| fresh | 66.30 / 67.16 | included | 34.78 / 34.98 | 1220.27 / 1225.42 |
| session | 17.86 / 20.25 | included | 33.69 / 33.84 | 1219.61 / 1223.19 |
| previous | 18.86 / 19.58 | included | 33.89 / 35.02 | 1224.67 / 1225.56 |
| inline | 21.50 / 21.90 | 7.49 / 7.89 | 45.50 / 46.00 | 1221.61 / 1225.45 |
| declarations | 17.47 / 18.65 | 7.27 / 8.11 | 45.53 / 46.41 | 1218.62 / 1225.19 |
| terms | 17.53 / 18.73 | 7.51 / 7.92 | 45.59 / 46.16 | 1218.56 / 1221.41 |
| batch-inline | 15.27 / 15.79 | 7.73 / 8.20 | 43.08 / 44.83 | 1219.12 / 1220.55 |
| batch-declarations | 11.31 / 11.80 | 7.33 / 7.74 | 43.69 / 44.44 | 1219.11 / 1220.89 |
| batch-terms | 10.93 / 11.74 | 7.28 / 7.83 | 44.05 / 44.50 | 1219.00 / 1219.25 |
| recipient | 9.60 / 10.84 | included | 32.28 / 32.88 | 1218.08 / 1222.00 |

### Cumulative seconds

| Path | original | format | alarm | stale | replace | advance | restore |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fresh | 9.16 / 10.27 | 18.04 / 20.91 | 26.96 / 31.10 | 35.85 / 39.99 | 45.16 / 49.08 | 55.13 / 58.18 | 66.30 / 67.16 |
| session | 9.02 / 10.95 | 10.48 / 12.54 | 11.93 / 14.13 | 13.37 / 15.48 | 14.83 / 17.11 | 16.36 / 18.77 | 17.85 / 20.24 |
| previous | 9.74 / 10.05 | 11.19 / 11.60 | 12.66 / 13.15 | 13.99 / 14.70 | 15.46 / 16.26 | 17.19 / 17.80 | 18.85 / 19.58 |
| inline | 9.42 / 9.83 | 11.54 / 11.93 | 13.67 / 14.07 | 15.29 / 15.65 | 17.37 / 17.70 | 19.44 / 19.73 | 21.48 / 21.89 |
| declarations | 8.65 / 9.54 | 10.13 / 11.08 | 11.60 / 12.60 | 12.96 / 14.01 | 14.43 / 15.60 | 15.95 / 17.11 | 17.46 / 18.63 |
| terms | 8.83 / 9.47 | 10.29 / 10.95 | 11.75 / 12.47 | 13.08 / 13.88 | 14.51 / 15.47 | 15.96 / 17.13 | 17.52 / 18.71 |
| batch-inline | 15.24 / 15.78 | 15.25 / 15.78 | 15.25 / 15.78 | 15.25 / 15.78 | 15.27 / 15.78 | 15.27 / 15.78 | 15.27 / 15.79 |
| batch-declarations | 11.29 / 11.79 | 11.29 / 11.79 | 11.29 / 11.79 | 11.30 / 11.79 | 11.30 / 11.79 | 11.30 / 11.79 | 11.30 / 11.80 |
| batch-terms | 10.91 / 11.72 | 10.92 / 11.73 | 10.92 / 11.73 | 10.92 / 11.73 | 10.92 / 11.73 | 10.92 / 11.73 | 10.92 / 11.73 |

Ticks include verification of the reply against the baseline. The batch paths can only deliver results after processing all the inputs. The totals also charge finalization.

### Paired comparisons

| Baseline | Candidate | Faster pairs | Paired saving s | Median ratio | Meets rule |
| --- | --- | ---: | ---: | ---: | --- |
| fresh | session | 5/5 | +46.912 | 3.589× | yes |
| session | previous | 2/5 | -0.260 | 0.986× | no |
| inline | declarations | 5/5 | +3.243 | 1.186× | yes |
| declarations | terms | 3/5 | +0.162 | 1.009× | no |
| inline | terms | 5/5 | +3.837 | 1.217× | yes |
| batch-inline | batch-declarations | 5/5 | +3.968 | 1.351× | yes |
| batch-declarations | batch-terms | 4/5 | +0.318 | 1.029× | yes |
| batch-inline | batch-terms | 5/5 | +4.158 | 1.382× | yes |
| terms | batch-terms | 5/5 | +6.604 | 1.595× | yes |

A positive saving means the candidate took less time. The ratio is baseline time divided by candidate time within a pair. The advance rule requires a positive median paired saving and at least four faster pairs out of five. It addresses this workload only. It cannot establish a reduction in independent authoring effort.

### What paid for itself

**Use a session for successive edits.** The seven public requests took a median of 66.30 s in separate processes and 17.86 s in a session. The session stayed ahead from replies 1, 2, 2, 2 and 1 respectively. The first reply varied from 0.39 s earlier to 0.68 s later. Both paths built the same imports on that first request. The six successful replies wrote 1,935,391 bytes per run. An independent audit of the initial packet alone took a median of 9.60 s.

**Share dependencies inside a graph.** Hold compiler reuse fixed in the internal controls. Each sequence of seven graphs requested 41,340 declarations and replayed 11,130 with sharing. The six successful graphs each replayed 1,590 declarations for four modules. In the failed graph only Board and Pulse reached replay. Sharing declarations saved a paired median of 3.243 s against separate kernels. Adding term sharing gave a combined saving of 3.837 s. Both comparisons won five pairs.

**The marginal benefit of sharing terms depended on the workload.** The sequence interned 64 step terms and used 14 repeated steps by reference, with fresh checks at the points of use. Against declaration sharing alone this won three of five sequential pairs, below the required four. It won four of five when the complete batch was known. That batch returned its first result after a median of 10.91 s. A reviewer waiting on each reply cannot submit the same batch in advance.

**Use the old packet for comparison.** The `previous` path validated nine proposals per sequence. Reading the packet, calculating the changes and checking the proposals together cost a paired median of 0.260 s extra. Only two pairs were faster. The first reply had no packet to reuse. As a secondary check, subtract the first cumulative time from each total and compare the six remaining requests. The previous-packet path won one pair and took a paired median of 0.406 s extra. Keep `--reuse` optional. The `session` command needs no old packet to share compiler products.

The timing rule applies to total paired times. A paired median need not equal the difference of two column medians. All trials finished. OS caches and ordinary desktop activity remained. Neither these tiny equations nor this host establishes how much time a different project will save.

## Repeat the checks

Use [the installed toolchain](../../docs/AUDIT.md#prepare-once) and run from the checkout root. The linkage census also needs Lean's C toolchain and `nm`. These commands compare the committed recordings and recreate the proof inputs without running the full timing trial.

```sh
python3 -ISB tests/test_projects.py
for study in matrix proofs reviews entries boundaries; do
  python3 -ISB "experiments/projects/$study.py"
done
python3 -ISB experiments/projects/report.py --check --replay
```

To measure this host separately, use a new output path. The reporter checks the protocol, review, ordering, work counters and bindings. New times will vary.

```sh
work=$(mktemp -d)
python3 -ISB experiments/projects/measure.py "$work/project.jsonl"
python3 -ISB experiments/projects/report.py --record "$work/project.jsonl" --replay
```

The five deterministic studies accept `--record` to regenerate their own JSON files in a new review. Use a clean, separately verified run for the [publication checks](../../CONTRIBUTING.md). The timing script writes its supplied filename. A one-round smoke trial with `--rounds 1` needs `--trial` at report time and cannot support the rankings.
