# From a program edit to a second decision

**AI pilot.** All 48 decisions were correct and unassisted. In the main comparison, the Entalith workflow with generation took **35.565 s more** across four join edits and **40.466 s more** across four literal edits than direct Lean. All four repairs used a proposal unchanged. Authors still had to model the edit and both roles had to explain it. The only comparison meeting the timing rule was explicit Entalith on joins. Its sign is sensitive to a coordinator delay. Neither workflow demonstrated a recurring advantage in both domains.

The [protocol](PROTOCOL.md) and [52 hashes](COMMITMENTS.sha256) were [published before implementation](https://github.com/yongsk0066/entalith/commit/4ab6aaf2c08087449800c276708cd97e1fc7e69e). They fix the programs, independent questions, procedures, order, observations and reference decisions. See the [task](TASK.md), [participant guide](GUIDE.md), [question schedule](order.json), [reference outputs](oracle.json) and [observations](numbers.json). The [earlier experiment](../application/EFFORT.md) used different changes and the 0.7 verifier.

The task hashes above predate the work. The coordinator fixed a separate [inventory of 197 tool and guide files](kit.json) locally before the first assignment. Its first public record accompanies the results. A checkout at [the study revision](https://github.com/yongsk0066/entalith/tree/88cbefcdba8c2b9b89bc4481776e109efc6b73ab) can reproduce the files. The Git history alone cannot establish which bytes were in use throughout the trial.

## What changed

All input bit positions and equation numbers start at zero. Each task begins with a base. Changes x and y are separate forks of that base. The following table uses **all** inputs admitted by the measured filter. Two nonempty filters can determine the same public reading even when they have no accepted input in common. A loss here means two compatible inputs give different readings. A rejected packet alone establishes neither proposition.

| Task | Edit | Inputs vs base | Allowed | In common | First row | Readings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| north/join | base | base | 16 | — | — | `1000` × 16 |
| north/join | x | restriction | 8 | 8 | 0 | `1000` × 8 |
| north/join | y | extension | 32 | 16 | 4 | `0111` × 16, `1000` × 16 |
| north/literal | base | base | 2 | — | — | `101` × 2 |
| north/literal | x | overlap | 2 | 1 | 0 | `101` × 2 |
| north/literal | y | overlap | 2 | 1 | 0 | `001` × 1, `101` × 1 |
| south/join | base | base | 16 | — | — | `0100` × 16 |
| south/join | x | extension | 32 | 16 | 4 | `0100` × 16, `1011` × 16 |
| south/join | y | overlap | 16 | 2 | 0 | `0100` × 16 |
| south/literal | base | base | 2 | — | — | `011` × 2 |
| south/literal | x | overlap | 2 | 1 | 0 | `011` × 1, `111` × 1 |
| south/literal | y | overlap | 2 | 1 | 0 | `011` × 2 |

One feature of these packs could reveal a pattern. Both join losses first changed row 4 and doubled the permitted count to 32. Both join repairs first changed row 0. A participant seeing a second join could guess the outcome from the first changed row alone. All four literal edits first changed row 0 and kept two inputs. Neither feature distinguishes the two outcomes there. We cannot tell from the timings whether anyone relied on this pattern.

An [independent check](design.py) enumerates all 4,096 input words for each Qristal question and all 256 bytes for each literal question. The [collector](observe.py) also compiles and runs the reviewed Rust code, checks both supplied inputs and compares the whole table. Across twelve programs this covers 26,112 rows per complete pass. The captures, compilers and attribution to the running applications remain assumptions. The tasks change code downstream of real calls. They share the former upstream sources. They do not sample twelve unrelated libraries.

## Who used which tools

There were four new author sessions and four other new recipient sessions. Each pair saw every task once across four blocks. Conditions and tasks rotated across positions. A matched edit compares different pairs on the **same** inputs, question and edit order. Each author and recipient could learn across blocks. The two changes in one block share their base. An independent role here means a separate session, submission and working directory. The roles share model training and hardware.

### Was the order of outcomes balanced?

The [assigned orders](order.json) give each pair two blocks starting with x and two starting with y. They do not balance the **outcome** of that first edit within a pair. R means repair first and L means loss first. The last column compares each later block with the pair's own first block, using the [sealed answers](oracle.json).

| Pair | Forks in block order | First outcomes | Same as block 1 in blocks 2–4 |
| ---: | --- | --- | ---: |
| 1 | xy xy yx yx | R R R R | 3/3 |
| 2 | yx yx xy xy | L L L L | 3/3 |
| 3 | yx yx xy xy | R R R R | 3/3 |
| 4 | xy xy yx yx | L L L L | 3/3 |

Simply repeating that first outcome would predict 12 of 12 later first edits without reading the changes. Each tool saw both orders equally often across pairs, and each matched comparison used the same order. The pilot cannot separate a participant effect from an effect of seeing repairs first throughout. A guess supplies neither a proof nor an explanation of the changed premise. The [recorded predictions](trials.json) discuss the changed equations or encodings. They cannot establish whether this pattern influenced anyone's prediction or time. This post hoc check leaves every time and score intact. The [proposed follow-up](HUMAN.md#separate-assistance-from-language) varies the first outcome under each tool.

### Which evidence did each workflow need?

- **LG and LX** use direct Lean and the [observation driver](Direct.lean). The independent recipient inspects executable source, compiles it and replays the theorem.
- **EX** uses explicit Entalith certificates at the command line. The recipient audits the packet with a separately supplied goal and the exact source.
- **GE** adds optional generation and repair to the Entalith CLI. The author still selects the question, inspects the proposal and submits the evidence for verification.
- For a loss, both sides use the same [pair checker](../application/pair.py) on the submitted assignments. The recorded times stop at the reproduced decision. A [separate replay](reproduce.py) constructs and audits a negative proof from that very pair under the candidate. It is outside the timed comparison.

All eight roles reported general familiarity with Rust, Python, Lean and binary arithmetic. None reported working on the verifier or seeing their assigned cases in advance. All had access to the same Pulse example and manuals, including worked changes from earlier studies. Several authors and recipients explicitly noted those examples during preparation. There were no requests for help or coordinator answers about proofs. This was a single host with Apple silicon, macOS, Lean 4.36.0, Python 3.15 and Rust 1.100.0. Both tools used the same library, strict axiom policy and pinned build inputs. Each role had an 878,440-byte kit. Each author additionally had a 33,330,182-byte native installation for GE only.

The coordinator knew the answer key. Participants received the released materials for their roles, one round at a time. The coordinator compared the written diagnoses against the fixed answer key, including the first changed equation and its effect, after the recipient wrote a decision. An [automated cross-check](pilot.py) compares headers, times, attempts, question identities, program tables and submissions. That code cannot judge an explanation, prove absence of prior exposure or authenticate historic timing. Access separation relied on participant instructions and distinct directories on the same account.

## Did a workflow save time?

The primary contrast is GE vs LG. EX vs LX tests explicit authoring separately. Negative differences mean less time for Entalith. The four paired changes per domain must be correct, comparable and unassisted, as must their bases. Both pack medians and both kind medians must be negative. Omitting one pack leaves just the other pack's two changes. A false approval blocks the affected route.

| Contrast | Domain | Scored | Median s | Range s | North | South | Repair | Loss | Pilot criterion |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GE vs LG | join | 4/4 | +6.994 | -0.491 to +22.068 | +6.936 | +10.847 | +6.994 | +10.789 | open |
| GE vs LG | literal | 4/4 | +10.514 | +2.576 to +16.861 | +8.591 | +11.643 | +9.719 | +10.514 | open |
| EX vs LX | join | 4/4 | -13.542 | -126.868 to +7.197 | -13.542 | -59.836 | -7.841 | -65.536 | met |
| EX vs LX | literal | 4/4 | +10.823 | +2.494 to +22.582 | +3.041 | +20.320 | +13.085 | +10.276 | open |

GE was quicker on two of eight edits, both joins, by less than half a second each. The author took longer on every edit. Both improvements depended on delivery or review. EX was quicker on three of four joins and none of four literals. Comparing GE directly with EX gives +42.200 s for joins and +14.309 s for literals in total. That last comparison confounds participants, edit order and available tools.

### Sensitivity to interruptions

The precommitted analysis above includes **all waiting**. There were two interruptions between release and dispatch. A coordinator restart delayed pair 1 on the GE south literal base. Another coordinator delay affected pair 3 on LX south join x. Release to the author's written prediction took 52.570 and 144.182 s respectively. Those intervals include reading and predicting. Neither timer was reset. The former enters base and cumulative costs only. The latter enters the EX comparison, where the difference on that edit alone was −126.868 s.

As an exploratory check, start **every** edit clock at its author's prediction. This removes legitimate work as well as both sides' initial waiting and cannot recover uninterrupted times. It leaves the main comparison unfavorable. EX south join x changes to +3.618 s and its pack and loss medians turn positive. Even omitting just that edit leaves only three of four comparisons, with +7.197 s for the one remaining south edit.

| After prediction | Domain | Median s | North | South | Repair | Loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GE vs LG | join | +6.467 | +6.467 | +7.710 | +3.944 | +10.232 |
| GE vs LG | literal | +13.223 | +10.573 | +14.753 | +12.103 | +13.223 |
| EX vs LX | join | +1.488 | -8.781 | +5.112 | -5.157 | +1.488 |
| EX vs LX | literal | +8.197 | +3.914 | +16.317 | +13.167 | +7.064 |

These are matched observations within one AI pilot. They cannot establish human benefit, the isolated effect of automation, a population effect or an S23 pass. Compare the [scripted five-arm measurement](COSTS.md#five-paths-through-the-same-edits) and the proposed [outside study](HUMAN.md).

### Each edit

Times run from release to the author through the recipient's written, reproduced decision. They include retries and waiting. Transfer runs from the last submitted file through delivery to the recipient. Author, transfer and recipient differences add to the elapsed difference. Collector and check differences are subsets of those intervals. Checks include the required stale controls. A cap charges 120 minutes for a base or 60 for an edit. Keep early stops at their observed cost. An ineligible row cannot establish a saving.

| Contrast | Pack | Domain | Edit | Outcome | Ent s | Lean s | Elapsed Δ | Author Δ | Transfer Δ | Recipient Δ | Collector Δ | Checks Δ | Eligible |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GE vs LG | north | join | x | repair | 105.866 | 91.503 | +14.363 | +15.750 | +0.597 | -1.984 | +0.473 | +8.286 | yes |
| GE vs LG | north | join | y | loss | 85.459 | 85.950 | -0.491 | +6.535 | -2.636 | -4.390 | -0.004 | +1.345 | yes |
| GE vs LG | south | join | x | loss | 94.107 | 72.039 | +22.068 | +12.829 | +1.282 | +7.957 | -0.339 | +1.843 | yes |
| GE vs LG | south | join | y | repair | 107.934 | 108.309 | -0.375 | +6.293 | -4.128 | -2.540 | -0.407 | +2.981 | yes |
| GE vs LG | north | literal | y | loss | 98.807 | 84.202 | +14.605 | +10.464 | +2.394 | +1.747 | -0.827 | +0.754 | yes |
| GE vs LG | north | literal | x | repair | 110.038 | 107.462 | +2.576 | +2.023 | -1.025 | +1.578 | -0.732 | +3.030 | yes |
| GE vs LG | south | literal | y | repair | 112.715 | 95.854 | +16.861 | +11.748 | -0.401 | +5.514 | +0.049 | +5.370 | yes |
| GE vs LG | south | literal | x | loss | 98.319 | 91.895 | +6.424 | +7.272 | -1.126 | +0.278 | +0.291 | +1.541 | yes |
| EX vs LX | north | join | y | loss | 75.983 | 80.187 | -4.204 | +0.516 | -1.824 | -2.896 | -0.402 | +0.369 | yes |
| EX vs LX | north | join | x | repair | 94.896 | 117.776 | -22.880 | -4.499 | -7.427 | -10.954 | -0.855 | -2.759 | yes |
| EX vs LX | south | join | y | repair | 101.666 | 94.469 | +7.197 | +4.907 | -2.275 | +4.565 | -0.362 | +1.871 | yes |
| EX vs LX | south | join | x | loss | 78.621 | 205.489 | -126.868 | -126.832 | -6.893 | +6.857 | -0.438 | +0.959 | yes |
| EX vs LX | north | literal | x | repair | 106.322 | 102.734 | +3.588 | +3.181 | +1.790 | -1.383 | +0.320 | +9.521 | yes |
| EX vs LX | north | literal | y | loss | 83.394 | 80.900 | +2.494 | +2.605 | +1.046 | -1.157 | +0.935 | +2.602 | yes |
| EX vs LX | south | literal | x | loss | 95.504 | 77.446 | +18.058 | +9.593 | +0.385 | +8.080 | +0.363 | +2.011 | yes |
| EX vs LX | south | literal | y | repair | 120.350 | 97.768 | +22.582 | +13.550 | +2.527 | +6.505 | +2.103 | +10.955 | yes |

### Where the time went

Each row covers two bases and four changes. Only **Base** includes initial authoring. All other times are totals across the four edits. Commands use the union of recorded intervals including collection, checks, arithmetic, preview and application. Time outside commands includes reasoning, reading, editing, recording the decisions, queueing and transfer. It has no direct interpretation as cognitive effort.

| Domain | Arm | Base s | Eligible edits | Charged s | Author s | Delivery s | Recipient s | Collection s | Checks s | Commands s | Outside commands s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | LG | 181.623 | 4/4 | 357.801 | 178.793 | 25.212 | 153.796 | 4.391 | 59.685 | 64.076 | 293.725 |
| join | GE | 208.984 | 4/4 | 393.366 | 220.200 | 20.327 | 152.839 | 4.114 | 74.140 | 81.300 | 312.066 |
| join | LX | 204.381 | 4/4 | 497.921 | 315.524 | 38.562 | 143.835 | 5.347 | 66.572 | 71.919 | 426.002 |
| join | EX | 177.802 | 4/4 | 351.166 | 189.616 | 20.143 | 141.407 | 3.290 | 67.012 | 70.302 | 280.864 |
| literal | LG | 193.539 | 4/4 | 379.413 | 200.991 | 21.323 | 157.099 | 40.859 | 57.393 | 98.252 | 281.161 |
| literal | GE | 272.791 | 4/4 | 419.879 | 232.498 | 21.165 | 166.216 | 39.640 | 68.088 | 110.374 | 309.505 |
| literal | LX | 187.709 | 4/4 | 358.848 | 187.436 | 19.188 | 152.224 | 38.912 | 54.994 | 93.906 | 264.942 |
| literal | EX | 218.216 | 4/4 | 405.570 | 216.365 | 24.936 | 164.269 | 42.633 | 80.083 | 122.716 | 282.854 |

Across all eight GE versus LG edits, authors added 72.914 s, delivery saved 5.043 s and recipients added 8.160 s. These sum to +76.031 s. Measured commands account for +29.346 s. This includes +10.772 s retrying stale evidence, +14.448 s on successful proofs and audits, −0.070 s on pair checks, −1.496 s collecting observations and 5.692 s previewing or applying proposals. There was no overlap. Even removing the GE preview and application times entirely while holding all else fixed would leave +70.339 s. This is an accounting bound on that one optimization. It cannot predict how a changed workflow would affect what participants do.

### Could faster commands alone have reversed the result?

For each domain, sum the two losses from the main comparison. Hold the entire LG run and all time outside GE commands fixed. First remove all GE command time except collection. Then remove even collection. This post hoc calculation changes no score. It bounds the time available to save on these executions.

| Two losses | GE − LG s | GE commands s | GE collection s | Δ keeping collection s | Δ without commands s |
| --- | ---: | ---: | ---: | ---: | ---: |
| join | +21.577 | 20.301 | 1.633 | +2.909 | +1.276 |
| literal | +21.029 | 37.941 | 20.167 | +3.255 | -16.912 |

With collection still required, even instant checks and previews leave both totals positive. Removing every GE command leaves the join losses 1.276 s slower in total. With two matched differences the median is half their sum, so that part of the [decision rule](PROTOCOL.md#what-counts) would still fail. This does not identify the cause of the remaining time. A different workflow might change reading, queueing, editing or discussion.

The trials suggest testing the whole handoff next. An author could inspect one change report with the proposed evidence, reasons and compact reproducible checks. The recipient would still select the question, rebuild the program comparison and verify the submitted evidence independently. Measure both roles and keep the same stale controls.

### Attempts and proposals

Counts include both roles, bases, changes and retries. A required stale rejection is an expected nonzero exit. A preview may return a conflict without a proposed edit. [Individual records](trials.json) retain the predictions and decisions, with counts and hashes of the attempts. Review the submitted proofs and pairs under `experiments/maintenance/submissions/` before executing any Lean.

| Arm | Attempts | Collect | Arithmetic | Stale | Preview | Apply | Proof | Pair | Other nonzero |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LG | 56 | 24 | 0 | 8 | 0 | 0 | 16 | 8 | 0 |
| GE | 76 | 24 | 0 | 8 | 12 | 8 | 16 | 8 | 4 |
| LX | 56 | 24 | 0 | 8 | 0 | 0 | 16 | 8 | 0 |
| EX | 56 | 24 | 0 | 8 | 0 | 0 | 16 | 8 | 0 |

12 of 12 observed questions had one executable digest each.

There were eight builds per question across the two roles and four arms. The digest compares builds within this trial. A repeat on the same machine using a different `CARGO_HOME` reproduced all twelve [committed tables](numbers.json). All six literal executables contained their registry path and changed digest. The six join executables were byte-identical. Compare the output tables when repeating the study on another installation.

For each edit the [scorer](pilot.py) checks that a single attempt identifies the actual base submission, its refusal and the recorded binding check. [Reproduce the refusal](reproduce.py) independently of the logged outcome.

The 16 bases, 16 repairs and 16 losses produced 96 independent program comparisons, 64 successful proof checks, 32 pair checks and 32 intended stale refusals. No trial failed, timed out, required help or produced a false approval. No proposals were discarded or corrected. GE offered one candidate on each base and repair. Its other four previews exited with code 2 and supplied conflict data. The authors submitted pairs and both sides checked them separately. All 244 recorded attempts are included.

The initial proof mattered. For south literal y, GE replaced witness 213 with 214. LG, LX and EX already had 214. For south join y the generated base witness 226 failed the changed record, whereas the captured input 3730 still worked. Its reading did not change. These are cases where the amount of repair depends on the chosen evidence. See the [loss theorem](../../docs/SEMANTICS.md#which-prior-premise-did-a-conflict-lose) and [follow-up with both base proofs](DIAGNOSIS.md). The participants saw no automatic trace from the conflicting bit back to a previous row.

During preparation before the freeze an old, public stale-proof control exposed an uncaught Lean type mismatch in the direct driver. We caught the replay error, reran the control and committed to the corrected driver before any assignments. The positive proof still had to pass and the stale proof had to fail for the intended reason. All twelve new program tables matched the independently enumerated controls before the freeze. All four paired installations completed.

## Setup and cumulative costs

For each pair we timed copying and checking the same [kit](kit.json) twice and preparing the optional native analyzer once. The two orientation times can overlap. Use their union plus the common installation time, divided equally across four blocks. Charge the entire additional native preparation to GE. The host already had Python, Lean, Rust and the pinned registry inputs. This excludes obtaining those dependencies, writing the coordinator software, selecting tasks and setting up upstream captures. Each observed rebuild inside a released task is charged to that task.

| Pair | Copy and check s | Author s | Recipient s | Orientation union s | Per block s | GE extra s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.543 | 66.665 | 51.306 | 66.665 | 16.802 | 24.912 |
| 2 | 0.542 | 45.422 | 40.500 | 52.020 | 13.140 | 27.481 |
| 3 | 0.546 | 49.069 | 39.895 | 52.552 | 13.275 | 28.884 |
| 4 | 0.573 | 49.022 | 46.255 | 59.045 | 14.904 | 26.960 |

Differences accumulate in actual order. **First** includes base and the first edit. **Both** includes all three. **Setup** is the difference in allocated costs. The last three columns add that cost. A reversal matters even if the first edit appears cheaper.

| Contrast | Pack | Domain | Order | Base Δ | First Δ | Both Δ | Setup Δ | Base with setup | First with setup | Both with setup |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GE vs LG | north | join | xy | -0.142 | +14.221 | +13.730 | +25.357 | +25.215 | +39.578 | +39.087 |
| GE vs LG | south | join | xy | +27.503 | +49.571 | +49.196 | +28.724 | +56.227 | +78.295 | +77.920 |
| GE vs LG | north | literal | yx | +18.031 | +32.636 | +35.212 | +25.717 | +43.748 | +58.353 | +60.929 |
| GE vs LG | south | literal | yx | +61.221 | +78.082 | +84.506 | +28.439 | +89.660 | +106.521 | +112.945 |
| EX vs LX | north | join | yx | -6.451 | -10.655 | -33.535 | -1.764 | -8.215 | -12.419 | -35.299 |
| EX vs LX | south | join | yx | -20.128 | -12.931 | -139.799 | +3.527 | -16.601 | -9.404 | -136.272 |
| EX vs LX | north | literal | xy | -2.068 | +1.520 | +4.014 | -3.527 | -5.595 | -2.007 | +0.487 |
| EX vs LX | south | literal | xy | +32.575 | +50.633 | +73.215 | +1.764 | +34.339 | +52.397 | +74.979 |

The four setup charges together were 340.724 s including common preparation once per pair. All four GE blocks finished behind LG both before and after charging setup. Neither domain reached a break-even point in these two edits. EX finished ahead of LX on both joins and behind on both literals after setup. These short sequences give no estimate of a long-run crossover. There is no common workload or tool version for subtracting the [earlier 0.7-tool times](../application/EFFORT.md) from these results.

## Reproduce the decisions

Use the [application build prerequisites](../application/registry/README.md), a trusted Lean installation and a clone with the [study revision](https://github.com/yongsk0066/entalith/tree/88cbefcdba8c2b9b89bc4481776e109efc6b73ab) in its history. The collector uses an offline Rust build. Inspect the historical Lean submissions and the Rust programs before compiling them. Run from the repository root.

```sh
study=experiments/maintenance
python3 -ISB "$study/design.py" --collect
kit=$(mktemp -d)
git archive 88cbefcdba8c2b9b89bc4481776e109efc6b73ab | tar -x -C "$kit"
python3 -ISB "$study/pilot.py" --check --kit "$kit"
python3 -ISB "$study/test_pilot.py"
python3 -ISBu "$study/reproduce.py"
```

The archive checks the 197 exact files used by the participants against [their inventory](kit.json). With a source snapshot alone, omit `--kit "$kit"` and the two archive setup lines. The remaining commands check the commitments, scoring and evidence with the current checkout.

The study review is `19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07`. The inventory hash is `0217ea20b036fad5fbfe2fbb8e17f3cf35d2b4ccf1c766c93fd25aa702ba8514`. On this review all 16 Lean theorems and 16 explicit or proposed Entalith proofs replayed at the selected goals. All 32 stale controls failed as intended. All 16 positive packets reproduced byte for byte. The 16 submitted conflict pairs yielded 16 further packets that could not answer the positive questions. A second workspace audited all 32 packets. The declaration names used in statements can coincide across tasks. Compare the separate goal hashes as well as the policy and dependencies.

Each successful positive submission must reproduce the selected theorem and policy. When the review matches, compare dependency counts and axiom lists and reconstruct Entalith packet identities. Retry base proofs against changed goals. For losses check each original pair, issue the conflict under a new claim and require refusal when asked for a unique reading. Replay the packets in a different workspace. This recreates the evidence. No command can rerun the original encounters or their clocks.
