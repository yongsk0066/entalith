# How much work did the changes take?

One independent AI author and one separate AI recipient reached the correct decision and identified the affected premise in all 12 rounds. Both routes proved the same four positive statements. Both produced two concrete counterexamples. **The two changes together took longer with Entalith in both applications.** This study establishes that someone outside the implementation could use the public language on these tasks. It gives no estimate for human maintenance time.

## Time to independent reproduction

The [protocol](../projects/AUTHORING.md) counts wall time from release of the question to the recipient's decision. Values below are seconds. Each median is over **two** changes, one repair and one conflict. The last column removes only the coordinator transfer as a sensitivity check. The primary result includes it.

| Domain | Route | Base | Repair | Conflict | Median change | Excluding transfer |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Join | Entalith | 269.356 | 226.660 | 208.534 | 217.5970 | 181.3085 |
| Join | Direct Lean | 283.803 | 179.466 | 212.358 | 195.9120 | 167.0205 |
| Literals | Entalith | 145.296 | 191.021 | 175.289 | 183.1550 | 155.0130 |
| Literals | Direct Lean | 208.487 | 155.962 | 148.801 | 152.3815 | 135.2155 |

Entalith's initial lead was 14.447 seconds on the join and 63.191 seconds on the literals. For repair and conflict respectively its paired differences were +47.194 and −3.824 seconds on the join, +35.059 and +26.488 seconds on the literals. Its median extra time was 21.685 and 30.7735 seconds. Excluding the transfer leaves both medians higher.

Across the base and both changes, the join took 704.550 seconds with Entalith and 675.627 with direct Lean. Literals took 511.606 and 513.250 seconds. If the exact two-change mix repeated, each pair would cost Entalith an extra 43.370 and 61.547 seconds respectively. The initial lead would disappear in the first pair on the join and the second pair on literals. There is no observed recurring saving to amortize setup. Extrapolation assumes identical costs.

The author used Entalith first on the join and Lean first on literals. The second route saw a familiar task, with the changes in reverse order. Setup, scheduling, shared host load, repeated exposure, individual witness choices and the extra issuer audit can all affect these differences. The direct proof uses the same reviewed library and can check a closed witness inside Lean. For positive submissions, the [scoring rule](effort.py) required the Entalith author to run both `verify` and a fresh `audit` on the issued packet before transfer. The direct author ran one `direct` check on the completed proof. Both routes charged the recipient for another independent check. The frozen [instructions](TRIAL.md#record-every-command) list the command forms. The scorer enforces this extra issuer check. A data packet avoids compiling the sender's source as Lean. That distribution property has a separate cost. No speed or population claim follows from one pair of participants.

### Sensitivity to the issuer audit

Subtract just the author's recorded `audit` durations on Entalith and keep the recipient's work, transfer and other times unchanged. The conflict used a pair on both routes and incurred no issuer audit. The adjusted median still exceeds the direct Lean median in both domains. This arithmetic does not measure what would have happened on a different schedule. The primary result above includes every check.

| Domain | Base audit | Repair audit | Adjusted median | Gap to Lean |
| --- | ---: | ---: | ---: | ---: |
| Join | 7.805 | 8.815 | 213.1895 | +17.2775 |
| Literals | 9.169 | 9.691 | 178.3095 | +25.9280 |

## Where the time went

The [trial record](trials.json) includes 36 attempts. Release to submission includes work before opening the file. Transfer includes coordinator inspection and delivery. Delivery to decision includes recipient queueing. The two check columns are **within** the corresponding role intervals. They use monotonic durations. Other intervals use UTC timestamps with millisecond resolution. Compilers and integration work could run at the same time as checks.

| Round | Author | Transfer | Recipient | Total | Author checks | Recipient checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| join-ent-base | 156.934 | 28.899 | 83.523 | 269.356 | 18.928 | 10.867 |
| join-ent-one | 121.485 | 31.839 | 73.336 | 226.660 | 28.233 | 11.674 |
| join-ent-two | 79.937 | 40.738 | 87.859 | 208.534 | 10.086 | 0.074 |
| join-lean-base | 139.166 | 50.439 | 94.198 | 283.803 | 11.713 | 12.162 |
| join-lean-two | 95.719 | 29.493 | 87.146 | 212.358 | 14.723 | 0.075 |
| join-lean-one | 84.681 | 28.290 | 66.495 | 179.466 | 23.796 | 11.595 |
| registry-lean-base | 103.717 | 19.455 | 85.315 | 208.487 | 12.189 | 17.184 |
| registry-lean-two | 67.790 | 14.072 | 66.939 | 148.801 | 14.361 | 0.065 |
| registry-lean-one | 77.734 | 20.260 | 57.968 | 155.962 | 22.125 | 12.404 |
| registry-ent-base | 68.623 | 15.119 | 61.554 | 145.296 | 20.371 | 10.642 |
| registry-ent-one | 84.555 | 28.110 | 78.356 | 191.021 | 26.996 | 8.036 |
| registry-ent-two | 77.903 | 28.174 | 69.212 | 175.289 | 7.784 | 0.064 |

The 12 charged intervals total 2,405.033 seconds. The gap between rounds is outside the clock. The [installation and training](README.md#what-the-participants-received) were shared across routes. The author's registry screening took another 219 seconds including reading the procedure (15), checking and ranking the available dump (52), checking the leading package (28), preparing dependencies (66), building (2), generating documentation (1) and inspecting the public items (55). The three-second dependency fetch overlaps preparation. Downloading the registry snapshot and preparing the questions were coordinator work.

### Author activities

The author's contemporaneous notes give approximate seconds from whole-second timestamps. Inspection includes prediction and translating the question. Writing includes the concrete model plus proof or the pair. Integration includes writing or adapting the program comparison. These intervals can overlap and exclude queueing, general tool use and the final explanation. They cannot be summed to reconstruct the clock above.

| Round | Inspect | Write | Integration | Cargo prep | Cargo run |
| --- | ---: | ---: | ---: | ---: | ---: |
| join-ent-base | 32 | 20 | 29 | — | — |
| join-ent-one | 9 | 26 | 14 | — | — |
| join-ent-two | 12 | 24 shared | 2 plus shared | — | — |
| join-lean-base | 15 + 13 library | 20 | 29 | — | — |
| join-lean-two | 15 | 9 | 14 | — | — |
| join-lean-one | 11 | 16 | 9 | — | — |
| registry-lean-base | 25 | 12 | 23 | 13 | 6 |
| registry-lean-two | 9 | 8 | 8 | 1 | 5 |
| registry-lean-one | 10 | 11 | 6 | <1 | 6 |
| registry-ent-base | 10 | 12 | 20 | 1 | 6 |
| registry-ent-one | 11 | 15 | 8 | 1 | 5 |
| registry-ent-two | 13 | 17 | 10 | <1 | 5 |

The author submitted the join conflict pair and comparison edit in one command. Its 24 seconds cannot be split. The first join compile took under one second, with later probe builds included in integration. The literal repair comparisons ran seven seconds after each integration edit. Cargo preparation includes staging, fetching and source inspection. The author reused the screening cache. The recipient fetched dependencies separately. Recipient Cargo reported 8.65, 5.12, 4.82, 5.06, 5.09 and 4.68 seconds in trial order.

## Failed attempts and edits

All eight unsuccessful verification attempts were the prescribed retries of the original evidence. Join source failed at the epoch, with 801 supplied for 802 or 803. Literal source failed at equation row zero under reversal and at row count under folding. The direct theorem had the wrong type in each case. The four stale packet refusals in the [follow-up replay](comparison.py) are separate controls. Each failure can be repeated with the base source and the changed question.

No attempt hit the time limit. Neither participant reported a discarded replacement draft, a build failure, a proof hint, an assistance request, an interruption or generated evidence. The recipient tried to read a direct replay log before it existed in `registry-lean-base` and read it after completion. The original process succeeded. All elapsed time stayed on the clock.

| Round | Source | Proof | With witness | Pair lines | Attempts | Stale |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| join-ent-base | 31 | 10 | 10 | 0 | 3 | 0 |
| join-ent-one | 8 | 5 | 5 | 0 | 4 | 1 |
| join-ent-two | 0 | 0 | 0 | 4 | 3 | 1 |
| join-lean-base | 15 | 5 | 7 | 0 | 2 | 0 |
| join-lean-two | 0 | 0 | 0 | 4 | 3 | 1 |
| join-lean-one | 8 | 5 | 6 | 0 | 3 | 1 |
| registry-lean-base | 14 | 5 | 7 | 0 | 2 | 0 |
| registry-lean-two | 0 | 0 | 0 | 4 | 3 | 1 |
| registry-lean-one | 2 | 0 | 1 | 0 | 3 | 1 |
| registry-ent-base | 27 | 9 | 9 | 0 | 3 | 0 |
| registry-ent-one | 16 | 4 | 4 | 0 | 4 | 1 |
| registry-ent-two | 0 | 0 | 0 | 4 | 3 | 1 |

[The counting rule](../authoring/line_counts.py) excludes empty lines and whole-line comments and takes the larger side of each changed block relative to the base. Source includes proof. Proof starts at the first certificate or claim, or at the theorem in Lean. After seeing zero changed theorem lines for a literal repair, we also counted from the first Lean witness definition. That sensitivity column includes one witness edit for that repair. The original measure is unchanged. Conflict rows leave the original proof in place as a failed control. The four-line `pair.json` replaces it as the answer and is counted separately.

The two literal base proofs used different witnesses. Lean's `0x42` still passed after reversing bits. Entalith's `0x4a` failed and was replaced by `0x52`. The changed equation order also moves source lines. These are observed author choices. The line counts do not establish minimum costs for either language.

## Program comparisons

[The integration record](integration.txt) preserves the 24 participant measurement scripts as inert text. Each `===` header gives the round, role, original filename and SHA-256 of the following bytes up to the next header or end of file. These scripts used private trial directories. For a fresh reproduction use the [join](join/check.py) and [literal](registry/check.py) runners. The report reads this archive without executing participant code.

| Round | Author lines | Changed | Recipient lines | Changed |
| --- | ---: | ---: | ---: | ---: |
| join-ent-base | 56 | 56 | 50 | 50 |
| join-ent-one | 56 | 1 | 36 | 47 |
| join-ent-two | 69 | 16 | 47 | 49 |
| join-lean-base | 54 | 54 | 30 | 30 |
| join-lean-two | 65 | 14 | 42 | 41 |
| join-lean-one | 54 | 1 | 32 | 27 |
| registry-lean-base | 41 | 41 | 32 | 32 |
| registry-lean-two | 48 | 9 | 33 | 31 |
| registry-lean-one | 41 | 2 | 30 | 30 |
| registry-ent-base | 44 | 44 | 30 | 30 |
| registry-ent-one | 44 | 3 | 30 | 26 |
| registry-ent-two | 49 | 7 | 32 | 27 |

These counts exclude blank and whole-line comment lines. Changed compares the script with the same role and route at base, or with the empty file for base. The recipient wrote new comparisons without access to earlier scripts. A diff measures textual overlap, which can occur even when a script is written again. None of these lines enter the proof counts.

## Recompute the record

```sh
python3 -ISB experiments/application/test_effort.py
python3 -ISB experiments/application/effort.py
python3 -ISB experiments/application/report.py --check
```

The line counts use single-line declaration markers. A draft with no evidence header still contributes its source edits. The sensitivity count recognizes a qualified `Witness` type before the theorem. These conventions cover the submitted forms and do not parse arbitrary Lean syntax.

The [scorer](effort.py) checks task order, role intervals, durations, goal and source digests, stale attempts and both reproductions. The [report](report.py) checks the tables against the [scores](effort.json) and integration scripts. The [baseline replay](baseline.json) binds packet digests to the original trial and the [current replay](comparison.json) checks the same statements and decisions after the upgrade. A recheck cannot recreate an agent's original timing, prior knowledge or independence.
