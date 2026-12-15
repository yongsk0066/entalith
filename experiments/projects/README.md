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

## Check the translation itself

The reports give a readable goal and list reachable declarations. Both can stay the same after an incorrect change to a term builder. [Readback](Readback.lean) inspects the actual Lean expression. It reads back the constant names, universes, list structure and natural literals without using the display strings or JSON echo. Six theorems cover arbitrary typed inputs.

- Reading the output of `Terms.goal` returns the original expectation, including the complete ordered branch list. Equal expressions imply equal expectations.
- Reading `Terms.raw` or the conclusion of `Terms.projection` returns the original source and projected value. The source includes the epoch, branch identifier, width, equations, right side, projection rows and offset.
- `edge_iff` characterizes equality of the producer and consumer expressions by equality of the source and value. The producer can choose different evidence or local names.

[Replay](Replay.lean) checks this proof separately in an empty kernel with 1,011 declarations and `propext` as the only axiom. It concerns the expression constructors. The parser, compiler, expression comparison and display still need independent tests. The [review changes](#change-the-review) include a case that breaks the round trip.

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

[Twelve controls](reviews.json) use [separately constructed reviews](reviews.py). The original packet fails all twelve. The verifier and policy are always selected independently of the packet.

| Edit | Calculation proposals | Result |
| --- | --- | --- |
| Change the sampling limit | Both | Same graph and selected dependencies |
| Register an unrelated driver and theorem | Both | The driver accepts 4 and rejects 16. The contract accepts `small` and rejects `unknown` |
| Edit the editor frontend | Both | Same statements and derivations |
| Edit the inference procedure's source | Neither | Same types, new derivation identity |
| Shift the branch number in the proposition and witness | Neither | Same dependency names, changed types. The independent translation proofs fail |
| Select the same project driver under a new module name | Neither | Same statements, new derivation identity |
| Reverse equality in the epoch check | Neither | Same names, new definitions and derivations, valid proof |
| Compare the witness epoch to the branch instead | Neither | All four modules fail |
| Add an indirect axiom under an unchanged theorem signature | Neither | Policy names the hidden axiom |
| Remove permission for `Quot.sound` | Neither | Policy refuses its transitive use |
| Remove a selected dependency | No build | Missing source |
| Select the wrong compiler revision | No build | Installation refused |

The translation control adds one to the branch identifier in both the source argument and the witness after decoding. The deliberately altered verifier can prove the resulting four propositions. Their displayed goals and dependency lists are unchanged. All four expression identifiers change. Three independent readback proofs fail to compile at the equality with the actual translator. A verifier with this edit would fail the release checks. The kernel alone cannot tell which branch the reviewer meant.

The addition extends the [trusted profile list](../../review/profiles.toml) with a [number check](SpareMain.lean) in a temporary installation. It uses the same name and schema lookup as the observation driver. A separate challenge exercises the [new theorem](Spare.lean) through `import reviewed`. The addition changes two registrations and adds two Lean modules. It needs no change to Core or the launcher. It supplies no general source syntax for the new judgment. [Other controls](../../tests/test_projects.py) reject an unregistered name, an incompatible schema or a mismatch with the actual library or goal declaration.

For the runnable cases, copy the new inventory over the previous recipes too. Even when the proposal passes the numeric checks, fresh evidence under the altered definitions or policy still fails where required. Separately [interleave edits](boundaries.py) in the other interpretations between two project checks. The [25 controls](boundaries.json) compare against cold aggregate results and refuse earlier evidence on all 22 changed bindings. They earn no cross-profile proof reuse.

## Measure the entry points

[The census](entries.py) compares actual module sets in a private build. The aggregate and isolated observation drivers agree on 63 reports, including 10 approvals with identical packets, 2 type checks, 9 open proofs, 29 refusals and 13 invalid submissions. The project census uses five graphs including a replacement proof and a broken relay. The [full lists](entries.json) preserve the module names.

| Driver | Staged | Loaded imports | Semantic environment | Linked | Sampling edit | Disjoint addition | Shared edit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `language.Main` | 53 | 52 | 12 | 53 | 5 | 0 | 11 |
| `language.ObservationMain` | 27 | 26 | 12 | 27 | 0 | 0 | 8 |
| `language.ProjectMain` | 30 | 29 | 12 | 30 | 0 | 0 | 10 |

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
| fresh | 66.23 / 69.01 | included | 33.92 / 34.12 | 1224.62 / 1225.27 |
| session | 17.66 / 18.40 | included | 33.89 / 34.30 | 1225.52 / 1228.50 |
| previous | 18.12 / 18.29 | included | 33.66 / 34.27 | 1221.12 / 1221.34 |
| inline | 21.33 / 22.84 | 7.95 / 8.88 | 46.89 / 47.52 | 1224.88 / 1227.70 |
| declarations | 18.09 / 18.67 | 8.14 / 8.33 | 46.27 / 47.42 | 1223.42 / 1228.28 |
| terms | 17.51 / 18.39 | 7.90 / 8.37 | 46.72 / 47.67 | 1225.52 / 1228.31 |
| batch-inline | 15.38 / 16.09 | 7.96 / 8.38 | 43.91 / 45.31 | 1222.00 / 1222.77 |
| batch-declarations | 11.79 / 12.23 | 7.86 / 8.25 | 44.78 / 45.23 | 1217.89 / 1221.75 |
| batch-terms | 11.45 / 11.78 | 7.79 / 8.04 | 44.02 / 44.86 | 1221.67 / 1221.95 |
| recipient | 9.99 / 10.23 | included | 31.80 / 32.06 | 1221.09 / 1221.25 |

### Cumulative seconds

| Path | original | format | alarm | stale | replace | advance | restore |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fresh | 9.45 / 10.22 | 19.07 / 20.05 | 28.48 / 30.06 | 38.01 / 39.85 | 47.16 / 49.86 | 56.78 / 59.73 | 66.23 / 69.01 |
| session | 9.27 / 9.83 | 10.68 / 11.29 | 12.11 / 12.74 | 13.41 / 14.09 | 14.81 / 15.52 | 16.24 / 16.95 | 17.65 / 18.39 |
| previous | 9.55 / 9.65 | 11.00 / 11.10 | 12.45 / 12.57 | 13.80 / 13.93 | 15.23 / 15.38 | 16.65 / 16.85 | 18.11 / 18.28 |
| inline | 9.82 / 10.73 | 11.81 / 12.87 | 13.81 / 14.99 | 15.31 / 16.58 | 17.31 / 18.65 | 19.33 / 20.74 | 21.32 / 22.82 |
| declarations | 9.45 / 9.65 | 10.90 / 11.13 | 12.33 / 12.59 | 13.65 / 13.97 | 15.13 / 15.45 | 16.58 / 17.10 | 18.08 / 18.66 |
| terms | 9.16 / 9.71 | 10.56 / 11.12 | 11.96 / 12.60 | 13.27 / 13.96 | 14.69 / 15.45 | 16.09 / 16.92 | 17.49 / 18.38 |
| batch-inline | 15.37 / 16.08 | 15.37 / 16.08 | 15.37 / 16.08 | 15.37 / 16.08 | 15.37 / 16.08 | 15.38 / 16.09 | 15.38 / 16.09 |
| batch-declarations | 11.77 / 12.21 | 11.78 / 12.22 | 11.78 / 12.22 | 11.78 / 12.22 | 11.78 / 12.22 | 11.78 / 12.22 | 11.78 / 12.22 |
| batch-terms | 11.44 / 11.76 | 11.44 / 11.77 | 11.44 / 11.77 | 11.44 / 11.77 | 11.44 / 11.77 | 11.45 / 11.77 | 11.45 / 11.77 |

Ticks include verification of the reply against the baseline. The batch paths can only deliver results after processing all the inputs. The totals also charge finalization.

### Paired comparisons

| Baseline | Candidate | Faster pairs | Paired saving s | Median ratio | Meets rule |
| --- | --- | ---: | ---: | ---: | --- |
| fresh | session | 5/5 | +48.021 | 3.751× | yes |
| session | previous | 1/5 | -0.256 | 0.986× | no |
| inline | declarations | 5/5 | +3.539 | 1.199× | yes |
| declarations | terms | 5/5 | +0.287 | 1.016× | yes |
| inline | terms | 5/5 | +3.826 | 1.219× | yes |
| batch-inline | batch-declarations | 5/5 | +3.620 | 1.312× | yes |
| batch-declarations | batch-terms | 5/5 | +0.339 | 1.030× | yes |
| batch-inline | batch-terms | 5/5 | +3.939 | 1.341× | yes |
| terms | batch-terms | 5/5 | +6.125 | 1.538× | yes |

A positive saving means the candidate took less time. The ratio is baseline time divided by candidate time within a pair. The advance rule requires a positive median paired saving and at least four faster pairs out of five. It addresses this workload only. It cannot establish a reduction in independent authoring effort.

### What paid for itself

**Use a session for successive edits.** The seven public requests took a median of 66.23 s in separate processes and 17.66 s in a session. Cumulative time stayed lower from replies 1, 1, 1, 2 and 1 in the five rounds. The first reply ranged from 0.95 s earlier to 0.41 s later. Both paths built the same imports on that first request. The six successful replies wrote 1,946,711 bytes per run. An independent audit of the initial packet alone took a median of 9.99 s.

**Share dependencies inside a graph.** Hold compiler reuse fixed in the internal controls. Each sequence of seven graphs requested 41,340 declarations and replayed 11,130 with sharing. The six successful graphs each replayed 1,590 declarations for four modules. In the failed graph only Board and Pulse reached replay. Sharing declarations saved a paired median of 3.539 s against separate kernels. Sharing declarations and terms together saved 3.826 s. Both comparisons won five pairs.

**Term references saved less than declaration sharing.** The seven graphs stored 64 step terms and used 14 repeated steps by reference. Each use still had a type check. Compared with sharing declarations alone, adding these references saved a paired median of 0.287 s in the sequential runs and 0.339 s in the batch. Both won five pairs. The batch needed all inputs before it could start. It delivered the first response after a median of 11.44 s.

The [earlier implementation](https://github.com/yongsk0066/entalith/blob/2eea07e2cf270a3987363659ac6d3cb42aa439e0/experiments/projects/README.md#what-paid-for-itself) won only three sequential pairs for this last change. It used a different verifier and produced smaller packets. Keep those trials separate. The benefit of sharing declarations was more consistent across the two builds.

**Use the old packet for comparison.** The `previous` path validated nine proposals per sequence. Reading the packet, calculating changes and checking proposals together cost a paired median of 0.256 s extra. Only one pair was faster. The first reply had no packet to reuse. As a secondary check, subtract its cumulative time from each total and compare the six remaining requests. With the previous packet they took longer in all five pairs, by a paired median of 0.083 s. Keep `--reuse` optional. The `session` command needs no old packet to share compiler products.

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
