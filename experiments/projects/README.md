# Follow a proof through an edit

A board reports two internal flags. Two files read those flags differently. If the board changes, can a reviewer tell which answer needs new evidence? [Try it with the public commands](../../docs/PROJECTS.md). The [predictions](PROTOCOL.md) and [procedure for the independent trial](AUTHORING.md) preceded their respective studies. See [the handoffs](../application/README.md) for the completed trial.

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

[The table reader](TableReadback.lean) shares the [ground literal and list decoder](Ground.lean). It inspects the actual `Conforms` and `Contract` applications. The result of `certify` is exactly the sole required premise of either reader rule if and only if the tables coincide. It covers different line numbers, every possible witness argument, the epoch and all entries of each table. Reading back the result recovers the full question, including the difference between `some 0` and `none`.

[The evidence argument](Decisions.lean) asks whether the checks can express the mathematical guarantee. It proves the converse to the rules in the [library](../../library/codebook/Contract.lean). Every true table property passes the provider check. Every true reader contract admits either a fitting witness or a conflicting pair within the one-byte bounds of the grammar. An empty set of matching inputs makes a proposed common value vacuous unless a witness is required. [The reader tests](../../tests/test_codebook.py) check such a case with a zero projection. They also try opposite claims on seven filters against an independent enumeration of the return bytes.

[Replay](Replay.lean) checks the three groups independently in fresh kernels. Each uses only `propext`. Counts are separate because their dependencies overlap.

| Group | Theorem roots | Reachable declarations |
| --- | ---: | ---: |
| Observation expressions | 6 | 1,014 |
| Table and query expressions | 5 | 972 |
| Evidence and contract equivalence | 3 | 732 |

The arguments start from typed data. The parser, compiler, executable expression comparison and display still need independent tests. The [review changes](#change-the-review) include two cases that break the round trip.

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

An additional [codebook control](reviews.py) shifts the epoch in the table expression by one, for both providers and readers. The row arithmetic is independent of that field. All seven modules still succeed at the new types, with unchanged displayed goals, declaration lists and axioms. The earlier packet is refused. All seven type identifiers change and both the provider and reader inverse proofs fail at the actual proposition constructors.

The addition extends the [trusted profile list](../../review/profiles.toml) with a [number check](SpareMain.lean) in a temporary installation. It uses the same name and schema lookup as the observation driver. A separate challenge exercises the [new theorem](Spare.lean) through `import reviewed`. The addition changes two registrations and adds two Lean modules. It needs no change to Core or the launcher. It supplies no general source syntax for the new judgment. [Other controls](../../tests/test_projects.py) reject an unregistered name, an incompatible schema or a mismatch with the actual library or goal declaration.

For the runnable cases, copy the new inventory over the previous recipes too. Even when the proposal passes the numeric checks, fresh evidence under the altered definitions or policy still fails where required. Separately [interleave edits](boundaries.py) in the other interpretations between two project checks. The [25 controls](boundaries.json) compare against cold aggregate results and refuse earlier evidence on all 22 changed bindings. They earn no cross-profile proof reuse.

[The read scope test](SCOPE.md) holds the questions fixed across seven helper layouts. Both modes reconstructed the same individual proofs and inspected the same files. The separate grant reduced the number of permission edits and allowed one dormant name on a merge. Changing even that unused permission invalidated the earlier handoff.

## Measure the entry points

[The census](entries.py) compares actual module sets in a private build. The aggregate and isolated observation drivers agree on 63 reports, including 10 approvals with identical packets, 2 type checks, 9 open proofs, 29 refusals and 13 invalid submissions. The observation project census uses five graphs including a replacement proof and a broken relay. A separate entry point checks the [encoder and four readers](../../docs/CODEBOOK.md). The [full lists](entries.json) preserve the module names.

| Driver | Staged | Loaded imports | Semantic environment | Linked | Sampling edit | Disjoint addition | Observation edit | Codebook edit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `language.Main` | 58 | 57 | 12 | 58 | 5 | 0 | 11 | 0 |
| `language.ObservationMain` | 32 | 31 | 12 | 32 | 0 | 0 | 8 | 0 |
| `language.ProjectMain` | 35 | 34 | 12 | 35 | 0 | 0 | 10 | 0 |
| `language.CodebookMain` | 19 | 18 | 1 | 19 | 0 | 0 | 0 | 4 |

Staged sources and linked initialization symbols include the driver. Imported modules exclude it. The semantic environment is the separately imported mathematical library. All columns exclude Lean's own toolchain. The last four columns count imports actually rebuilt when unchanged products from a known private build are available. The driver always runs from source in that control. A production session closes on a lock change. The linked executables and cross-review product transfers are experiments. The [standalone decoder](../session/README.md#independent-goal-bytes) and [reference types](../../tests/Reference.lean) give separate checks of goal interpretation.

## Time the edit sequence

Use the [paired protocol](PROTOCOL.md) on one Apple M2 Max with macOS 27.3 and Python 3.15.3. The [measurement](measure.py) rotates ten paths in five rounds. Begin with the original. Reformat Board, change the alarm view, break the epoch binding, replace the proof, advance all relevant epochs and restore the original. Each change is relative to the declared base. Six packets per issuing path per round must match the independent baseline byte for byte. The stale edit must issue none.

- `fresh` starts a public verification per edit. `session` keeps compiler products between edits. `previous` adds the original packet as a proposal after the first reply, including the cost to read and validate it.
- `inline` uses a fresh kernel per file. `declarations` shares only replayed declarations. `terms` shares proved expressions too. These three controls use the same internal session API, without a previous packet. Their `batch-` counterparts know the entire sequence at the outset and use a single invocation. No graph inherits another's terms.
- `recipient` measures one public audit of the original, including a source build and comparison against the independently supplied project. It has no session or proposed calculations. It is a single audit, outside the seven-request ranking.

The benchmark ran separately from other Entalith tests. Desktop activity continued. All rounds are included. Compare within pairs and use the raw spread before drawing conclusions about small differences. The change of review and host load limits comparisons of absolute times across versions.

Start the clock after preparing fixture files and reference bytes. Include file capture, verification, issuance, storage and comparison. Public commands include command startup. For internal controls, preparation runs from entry to the control through request capture and staging until driver invocation. It is a subset of total time. For public commands it remains included in the totals. [Raw records](performance.jsonl) include every cumulative reply time. Each pair of values below is median / nearest-rank p95 across five trials. Here p95 is the largest observed value. Peak resident sizes are separate OS high-water marks for the trial parent and waited-for children. They are neither a sum nor a measure of simultaneous whole-system usage.

### Totals and memory

| Path | Total s | Prepare s | Parent MiB | Children MiB |
| --- | ---: | ---: | ---: | ---: |
| fresh | 75.19 / 79.44 | included | 35.52 / 35.86 | 1206.89 / 1212.77 |
| session | 19.18 / 20.21 | included | 35.39 / 35.56 | 1208.50 / 1208.97 |
| previous | 19.07 / 21.47 | included | 35.27 / 35.88 | 1208.70 / 1212.34 |
| inline | 22.88 / 24.96 | 9.42 / 10.45 | 48.83 / 49.59 | 1208.86 / 1212.16 |
| declarations | 19.20 / 20.44 | 9.41 / 10.06 | 49.25 / 49.55 | 1208.47 / 1209.31 |
| terms | 18.71 / 21.43 | 9.31 / 10.97 | 48.78 / 49.33 | 1208.78 / 1212.56 |
| batch-inline | 16.66 / 18.96 | 9.18 / 11.05 | 44.36 / 44.92 | 1203.31 / 1214.31 |
| batch-declarations | 13.01 / 13.52 | 9.14 / 9.61 | 45.50 / 45.67 | 1205.31 / 1205.81 |
| batch-terms | 13.02 / 13.39 | 9.33 / 9.56 | 44.81 / 45.34 | 1205.48 / 1206.83 |
| recipient | 11.45 / 12.07 | included | 33.36 / 33.50 | 1204.45 / 1204.75 |

### Cumulative seconds

| Path | original | format | alarm | stale | replace | advance | restore |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fresh | 10.77 / 11.68 | 21.49 / 22.63 | 32.30 / 33.74 | 43.09 / 45.08 | 53.74 / 56.47 | 64.55 / 67.81 | 75.19 / 79.44 |
| session | 10.97 / 11.73 | 12.36 / 13.15 | 13.72 / 14.57 | 15.14 / 15.90 | 16.48 / 17.31 | 17.83 / 18.76 | 19.17 / 20.20 |
| previous | 10.86 / 12.82 | 12.24 / 14.31 | 13.63 / 15.72 | 14.91 / 17.04 | 16.29 / 18.59 | 17.67 / 20.02 | 19.06 / 21.46 |
| inline | 11.19 / 12.34 | 13.19 / 14.51 | 15.20 / 16.78 | 16.68 / 18.38 | 18.84 / 20.48 | 20.87 / 22.71 | 22.87 / 24.95 |
| declarations | 10.61 / 11.29 | 12.01 / 12.79 | 13.44 / 14.30 | 14.75 / 15.74 | 16.19 / 17.34 | 17.70 / 18.89 | 19.18 / 20.42 |
| terms | 10.54 / 12.46 | 11.91 / 13.94 | 13.27 / 15.44 | 14.53 / 16.81 | 15.91 / 18.30 | 17.31 / 19.78 | 18.69 / 21.41 |
| batch-inline | 16.64 / 18.94 | 16.64 / 18.94 | 16.64 / 18.94 | 16.64 / 18.94 | 16.64 / 18.95 | 16.65 / 18.95 | 16.65 / 18.95 |
| batch-declarations | 12.99 / 13.50 | 13.00 / 13.50 | 13.00 / 13.50 | 13.00 / 13.50 | 13.00 / 13.50 | 13.00 / 13.51 | 13.01 / 13.51 |
| batch-terms | 12.99 / 13.37 | 12.99 / 13.37 | 12.99 / 13.38 | 13.00 / 13.38 | 13.00 / 13.38 | 13.00 / 13.38 | 13.00 / 13.38 |

Ticks include verification of the reply against the baseline. The batch paths can only deliver results after processing all the inputs. The totals also charge finalization.

### Paired comparisons

| Baseline | Candidate | Faster pairs | Paired saving s | Median ratio | Meets rule |
| --- | --- | ---: | ---: | ---: | --- |
| fresh | session | 5/5 | +56.084 | 3.930× | yes |
| session | previous | 2/5 | -0.197 | 0.990× | no |
| inline | declarations | 5/5 | +4.025 | 1.213× | yes |
| declarations | terms | 4/5 | +0.393 | 1.021× | yes |
| inline | terms | 5/5 | +3.951 | 1.211× | yes |
| batch-inline | batch-declarations | 5/5 | +3.698 | 1.285× | yes |
| batch-declarations | batch-terms | 4/5 | +0.122 | 1.009× | yes |
| batch-inline | batch-terms | 5/5 | +3.600 | 1.279× | yes |
| terms | batch-terms | 5/5 | +5.803 | 1.450× | yes |

A positive saving means the candidate took less time. The ratio is baseline time divided by candidate time within a pair. The advance rule requires a positive median paired saving and at least four faster pairs out of five. It addresses this workload only. It cannot establish a reduction in independent authoring effort.

### What paid for itself

**Use a session for successive edits.** The seven public requests took a median of 75.19 s in separate processes and 19.18 s in a session. The first reply ranged from 0.40 s earlier to 0.47 s later. Both paths built the same imports on that first request. By reply two the session led in every pair and stayed ahead. The six successful replies wrote 1,950,041 bytes per run. An independent audit of the initial packet alone took a median of 11.45 s.

**Share dependencies inside a graph.** Hold compiler reuse fixed in the internal controls. Each sequence of seven graphs requested 41,340 declarations and replayed 11,130 with sharing. The six successful graphs each replayed 1,590 declarations for four modules. In the failed graph only Board and Pulse reached replay. Sharing declarations saved a paired median of 4.025 s against separate kernels. Sharing declarations and terms together saved 3.951 s. Both comparisons won all five pairs.

**Term references saved less than declaration sharing.** The seven graphs stored 64 step terms and used 14 repeated steps by reference. Each use still had a type check. Compared with sharing declarations alone, references saved a paired median of 0.393 s on successive requests and 0.122 s in the batch. Each comparison won four of five pairs. The batch needed all inputs before starting and delivered its first response after a median of 12.99 s.

The [0.7 trials](https://github.com/yongsk0066/entalith/blob/v0.7.0/experiments/projects/README.md#what-paid-for-itself) found an additional saving from references in all five pairs on each workload. Both releases met the rule for sharing declarations and for adding term references. We measure each contribution separately.

**Use the old packet for comparison.** The `previous` path validated nine proposals per sequence. Including the cost of reading the packet, calculating changes and checking proposals, the paired median cost rose by 0.197 s. Only two pairs were faster. The first reply had no packet to reuse. Subtracting its time from each total gives a secondary comparison of the six remaining requests. Three pairs were faster with the old packet, with a paired median saving of 0.024 s. Keep `--reuse` optional. The `session` command needs no old packet to share compiler products.

**Why do the medians point in different directions?** The `previous` column has a lower median (19.07 s) than `session` (19.18 s). They come from rounds four and two respectively. Within the [same rounds](performance.jsonl), subtracting `session` time from `previous` time gives +1.258, +0.340, +0.197, −0.037 and −0.623 s. The timing rule uses the middle of these five differences when sorted. All trials finished with OS caches and ordinary desktop activity. The results describe these small graphs on one host.

## Repeat the checks

Use [the installed toolchain](../../docs/AUDIT.md#prepare-once) and run from the checkout root. The linkage census also needs Lean's C toolchain and `nm`. These commands compare the committed recordings and recreate the proof inputs without running the full timing trial.

```sh
python3 -ISB tests/test_projects.py
python3 -ISB tests/test_codebook.py
for study in matrix proofs reviews entries boundaries scope; do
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
