# Which parts of a change cost time?

Use published tasks for engineering comparisons. The [independent protocol](PROTOCOL.md) reserves different changes for the participants. The experiments below repeat fixed work on one Apple M2 Max with macOS 27.3, Lean 4.36.0 and Python 3.15.3. Each comparison uses a specified endpoint. Desktop activity, order, file caches and load vary. Times describe this workload. The [repetition after the pilot](followup/README.md) checks the same machine decisions with the added conflict trace. Its clocks are separate throughout.

## What was already possible

[One author and one recipient](../application/EFFORT.md) used 0.7 tools in the trial published with 0.8. The [recalculation](baseline.py) checks their [36 commands](../application/trials.json) and the [original report](../application/effort.json). Add only the four changes per route. Positive differences mean more time for Entalith.

| Four changes | Entalith s | Direct Lean s | Difference s |
| --- | ---: | ---: | ---: |
| wall | 801.504 | 696.587 | +104.917 |
| author | 363.880 | 325.924 | +37.956 |
| handoff | 128.861 | 92.115 | +36.746 |
| recipient | 308.763 | 278.548 | +30.215 |
| commands | 92.947 | 99.144 | -6.197 |
| refusal | 36.901 | 53.156 | -16.255 |
| success | 56.046 | 45.988 | +10.058 |
| extra | 18.506 | 0.000 | +18.506 |

The first three phase times sum to wall time. Commands run **inside** those intervals. Refusals and successes partition command time. The extra issuer audit was a subset of successes. Subtracting it changes the arithmetic but cannot recreate the workflow without it. Elapsed time outside measured commands includes waiting.

Revisit the two repairs with the [0.8 producer](https://github.com/yongsk0066/entalith/blob/9bae2a298100e87841dce753d14cc041df60980e/repair/producer.py). It could select the same valid witness on either side of each change. The original author had replaced a witness on the literal task. The join retained all 16 inputs. In the literal task the two sets of two inputs shared just one. On both tasks all seven combinations can be obtained by following the original equation occurrences.

[The finite check](baseline.py) recomputes the two domains by enumeration. It then exercises the **0.9** row transformation on all 40,320 and 5,040 orders of the revised equations. It compares the reconstructed coefficients and constants with the originals. Separate controls include repeated rows, missing copies and changed right sides. This explains these old repairs. [The general theorem](../../docs/SEMANTICS.md#when-a-guarantee-survives) requires independent conditions on the new reading and witness.

## Fresh verification

The [eight pairs](versions.jsonl) reissue the same covered reader from a new directory each time. Both versions use 58 local modules in the driver, 62 with the selected challenge. The [runner](versions.py) checks every locked local source. The two packet digests must stay fixed within their own versions. Load is the one-minute average before a pair. Ratio is 0.9 time divided by 0.8 time. Cumulative times include every run.

| Pair | First | Load | 0.8 s | 0.9 s | Ratio | Running 0.8 s | Running 0.9 s |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8 | 7.16 | 12.7727 | 13.4979 | 1.057 | 12.7727 | 13.4979 |
| 2 | 0.9 | 7.98 | 13.1456 | 13.7456 | 1.046 | 25.9183 | 27.2435 |
| 3 | 0.9 | 8.27 | 13.1470 | 12.8540 | 0.978 | 39.0653 | 40.0975 |
| 4 | 0.8 | 8.31 | 12.9291 | 13.0090 | 1.006 | 51.9944 | 53.1065 |
| 5 | 0.8 | 8.57 | 12.5030 | 12.3584 | 0.988 | 64.4974 | 65.4648 |
| 6 | 0.9 | 8.45 | 12.3020 | 12.3173 | 1.001 | 76.7994 | 77.7821 |
| 7 | 0.9 | 7.98 | 12.1127 | 12.4796 | 1.030 | 88.9121 | 90.2616 |
| 8 | 0.8 | 7.28 | 12.1022 | 12.0852 | 0.999 | 101.0144 | 102.3469 |

**Measured.** Median fresh verification took 12.638 s with 0.8 and 12.667 s with 0.9. In 5 of eight pairs 0.9 took longer. The median **paired** ratio was 1.004, with 1.002 when 0.8 ran first and 1.016 in the opposite order. Over all eight requests 0.9 took 1.332 s more. Both packets occupy 6,515 bytes. The proof and dependency reports agreed after removing the release bindings. Equal module counts do not establish equal compilation costs.

The first two pairs alone account for 1.325 s of the 1.332 s cumulative increase. The later differences change sign. Keep all eight pairs. This measurement supports no claim of a speedup or a bound on the cost of an arbitrary change. The scripts separate order, load and packet identity. They cannot isolate the effect of any single new module.

## Evidence after a change

[The runner](repairs.py) starts with the old source and question, the new model and the independent new question. It times input copying, a required rejection against the new question, candidate search and selection, issuance, local transfer and a separate clean recipient. For each of four tasks, rotate the five routes over five rounds. A positive difference in **Paired ms** means slower than rebuilding in the same round. Require a negative median and four wins out of five before considering an optimization for that workload.

| Route | Additional work included |
| --- | --- |
| `rebuild` | Start fresh. For a loss, find and check a conflict |
| `witness` | Read both models and try the previous word before reconstructing rows |
| `translate` | Also follow individual equation occurrences and check the proposed combinations |
| `fallback` | Try an old source bound to a mismatched question, require refusal, then rebuild |
| `previous` | Use the 0.8 installation and generator. On loss, check a known pair arithmetically on each side |

For a repair the proposer runs twice, for preview and explicit selection. For loss the 0.9 proposer emits an objection, the issuer checks it and the recipient audits the independent negative claim. The 0.8 loss path had no such packet and starts with a known pair. Exclude that row from paired comparisons. Translating combinations still issues an ordinary proof. A separate comparison below uses the earlier theorem itself.

The [100 raw records](repairs.jsonl) include load, input sizes and retained bytes. Report medians except for maximum time and peak memory. **Proposal** combines preview, selection and any discarded attempt, including file reads and validation. Refusal, issue and receipt include process startup. Sent bytes include the submitted evidence and any packet. The recipient chooses its question separately. Peak is the largest child high-water mark observed by the worker for that task. It omits the worker itself and is not a concurrent memory total. Column medians need not add up to the median total.

| Program | Edit | Route | Total s | Maximum s | Refusal s | Proposal ms | Issue s | Receipt s | Peak MiB | Sent B | Paired ms | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | loss | rebuild | 27.400 | 38.708 | 8.273 | 421.0 | 9.295 | 9.394 | 1220.7 | 78844 | — | — |
| join | loss | witness | 27.491 | 29.937 | 8.252 | 434.7 | 9.395 | 9.505 | 1224.4 | 78844 | -22.1 | 3/5 |
| join | loss | translate | 27.381 | 32.973 | 8.198 | 426.8 | 9.425 | 9.436 | 1221.5 | 78844 | -98.3 | 4/5 |
| join | loss | fallback | 27.789 | 32.959 | 8.299 | 812.8 | 9.324 | 9.367 | 1221.5 | 78844 | +254.3 | 1/5 |
| join | loss | previous | 8.831 | 10.482 | 8.250 | 420.4 | 0.066 | 0.066 | 1210.6 | 94 | — | — |
| join | repair | rebuild | 26.420 | 26.702 | 8.129 | 848.5 | 8.619 | 8.544 | 1232.4 | 80811 | — | — |
| join | repair | witness | 26.348 | 26.815 | 8.275 | 875.1 | 8.568 | 8.579 | 1224.6 | 80812 | +207.2 | 1/5 |
| join | repair | translate | 26.254 | 27.757 | 8.244 | 845.8 | 8.625 | 8.469 | 1232.5 | 80812 | -292.0 | 3/5 |
| join | repair | fallback | 26.526 | 26.933 | 8.134 | 1215.2 | 8.593 | 8.568 | 1230.6 | 80811 | -19.4 | 3/5 |
| join | repair | previous | 26.186 | 26.400 | 8.199 | 831.1 | 8.568 | 8.581 | 1228.6 | 80811 | -233.7 | 3/5 |
| registry | loss | rebuild | 27.207 | 27.666 | 8.166 | 424.0 | 9.328 | 9.287 | 1215.9 | 78727 | — | — |
| registry | loss | witness | 27.214 | 27.613 | 8.275 | 433.0 | 9.228 | 9.283 | 1221.7 | 78727 | -40.1 | 3/5 |
| registry | loss | translate | 27.435 | 27.932 | 8.137 | 428.0 | 9.356 | 9.354 | 1222.2 | 78727 | -72.4 | 4/5 |
| registry | loss | fallback | 27.805 | 28.023 | 8.220 | 813.0 | 9.351 | 9.386 | 1214.5 | 78727 | +455.0 | 0/5 |
| registry | loss | previous | 8.723 | 8.848 | 8.168 | 416.9 | 0.067 | 0.065 | 1213.8 | 86 | — | — |
| registry | repair | rebuild | 26.154 | 28.771 | 8.280 | 845.4 | 8.486 | 8.507 | 1219.8 | 80417 | — | — |
| registry | repair | witness | 26.202 | 27.151 | 8.250 | 851.5 | 8.609 | 8.432 | 1217.8 | 80417 | +51.4 | 2/5 |
| registry | repair | translate | 26.437 | 26.970 | 8.314 | 844.9 | 8.539 | 8.698 | 1215.1 | 80417 | -242.7 | 3/5 |
| registry | repair | fallback | 26.582 | 27.784 | 8.181 | 1243.5 | 8.740 | 8.649 | 1218.8 | 80417 | +671.6 | 1/5 |
| registry | repair | previous | 26.378 | 27.511 | 8.352 | 836.4 | 8.651 | 8.571 | 1221.4 | 80417 | +223.5 | 2/5 |

**What survived.** Each task began with 1,429 bytes of join evidence and question or 1,159 bytes for the literal. The join repair kept its witness and all four combinations. The literal repair kept all three combinations but had to find a new witness. On the losses the old witnesses still fit. One result bit in each case lost its justification. Three of four combinations and two of three could still be translated. The conflict proofs establish why no replacement can recover every bit.

**What saved time.** Translation was faster in three of five paired repairs on each program. Retaining only a witness won once on the join and twice on the literal. Neither meets the rule for a repair. The 0.8 path had three faster repairs on the join and two on the literal against a fresh 0.9 proposal. With a mismatched prior question the median discarded request alone cost 414 ms. All 20 fallbacks returned the same evidence and packet as rebuilding.

Translation met the numerical rule on both **losses** with four wins out of five. The output on each loss was byte-identical to the one produced from scratch. Across the two repairs and two losses together it saved a median of 106 ms per task but the proposal stage itself cost a median of **4 ms more** in paired differences. The fifth join loss alone accounts for 5.735 s of the 6.403 s aggregate saving. Its rebuild took 38.708 s, including 15.227 s for issue and 11.836 s for refusal. Keep comparison optional. Use it to understand an edit. These results do not establish faster construction of a conflict.

### Inside a warm preview

After the main measurements, use [one native analyzer](phases.py) to locate costs within the proposal stage. The [80 calls](phases.jsonl) follow the same order, omitting the previous version and measuring just the unsuccessful part of each fallback as `discard`. Timing wrappers call the unmodified advisory functions. Check every suggested source or conflict against the matching full run. Each discard must stop at model validation. No files are issued in this comparison.

Values are five-run medians in **milliseconds**. Starting the worker once took 192.18 ms outside the table. Capture includes path lookup, lock validation and reading the selected files. Decode is initial parsing and validation of the question or questions. Model, prior and candidate time the corresponding Lean analyzer requests. Compare validates the two models, relates their branches and tries to retain evidence. Propose includes any reconstruction and counterexample search. Recheck times the final input comparison, which reads the files again. Total includes preparation of analysis requests, checking the returned edit, formatting the preview, Python overhead and timing instrumentation. A dash means no call.

| Program | Edit | Route | Capture | Decode | Model | Prior | Compare | Propose | Candidate | Recheck | Total |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | loss | discard | 5.940 | 0.140 | 1.030 | 1.195 | 0.011 | — | — | — | 8.539 |
| join | loss | rebuild | 5.717 | 0.069 | 1.067 | — | — | 0.116 | — | 5.725 | 12.996 |
| join | loss | translate | 6.170 | 0.138 | 1.028 | 1.310 | 0.382 | 0.103 | — | 6.102 | 15.983 |
| join | loss | witness | 5.802 | 0.141 | 1.004 | 1.360 | 0.326 | 0.102 | — | 6.299 | 15.694 |
| join | repair | discard | 6.133 | 0.145 | 1.058 | 1.170 | 0.014 | — | — | — | 8.892 |
| join | repair | rebuild | 6.593 | 0.072 | 1.064 | — | — | 0.164 | 1.211 | 6.587 | 16.488 |
| join | repair | translate | 6.098 | 0.147 | 1.052 | 1.303 | 0.425 | 0.118 | 1.182 | 5.805 | 16.944 |
| join | repair | witness | 6.209 | 0.140 | 1.035 | 1.296 | 0.338 | 0.254 | 1.234 | 6.526 | 17.676 |
| registry | loss | discard | 6.216 | 0.141 | 0.914 | 1.038 | 0.012 | — | — | — | 8.668 |
| registry | loss | rebuild | 5.550 | 0.065 | 0.898 | — | — | 0.096 | — | 6.082 | 12.780 |
| registry | loss | translate | 6.443 | 0.145 | 0.908 | 1.179 | 0.284 | 0.087 | — | 6.301 | 15.683 |
| registry | loss | witness | 6.034 | 0.137 | 0.920 | 1.159 | 0.263 | 0.083 | — | 6.377 | 15.154 |
| registry | repair | discard | 5.640 | 0.137 | 0.949 | 1.039 | 0.010 | — | — | — | 8.036 |
| registry | repair | rebuild | 5.909 | 0.068 | 0.917 | — | — | 0.104 | 1.050 | 6.350 | 14.931 |
| registry | repair | translate | 6.074 | 0.130 | 0.927 | 1.113 | 0.273 | 0.150 | 1.089 | 6.124 | 16.622 |
| registry | repair | witness | 6.035 | 0.148 | 0.974 | 1.172 | 0.261 | 0.160 | 1.060 | 6.463 | 17.180 |

Across the 20 translation requests the median total was 16.19 ms. The median share spent on capture and recheck together was 76.6%. Branch comparison and transfer took 0.34 ms at the median. The 20 rebuilds took 14.12 ms at the median, with 85.5% spent on capture and recheck by the same measure. A faster row solver alone has limited leverage here. Any attempt to avoid repeated reads must still detect changed files before returning a result.

## Reusing the earlier theorem

In a separate [20 runs](transfers.jsonl) on the two public repairs, compare translating rows with [applying the earlier guarantee](../../docs/CHANGE.md#what-the-verifier-checks). This exploratory comparison was added after registration. It follows the two main machine studies. Start with the join and switch the application order each round. Within the first application translate first, within the second transfer first. **Paired ms** compares `transport` to `translate` within this series. A positive difference means transferring the theorem took longer.

Both routes start with the old submission and require its rejection under the new question. They finish with the same claim about the current reading. [The preservation judgment](../../library/binary/Decision.lean) reduces to that contract. [Check](costs.py) the actual current observation, answer, policy and axioms on every run. The proof dependencies and approval identities can differ.

Translation needs preview and selection. Transfer writes a substitution in one request. It sends the previous proof inside the new evidence and charges the recipient for selecting and reading the previous question as well. The verifier reconstructs both arguments. These are the costs of two available workflows. Their difference cannot isolate the runtime of the substitution lemma.

| Program | Edit | Route | Total s | Maximum s | Refusal s | Proposal ms | Issue s | Receipt s | Peak MiB | Sent B | Paired ms | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | repair | translate | 26.711 | 26.926 | 8.416 | 855.4 | 8.562 | 8.734 | 1226.2 | 80812 | — | — |
| join | repair | transport | 28.951 | 32.062 | 8.312 | 441.3 | 10.163 | 10.005 | 1286.9 | 84696 | +2371.1 | 0/5 |
| registry | repair | translate | 26.521 | 27.648 | 8.330 | 876.6 | 8.707 | 8.631 | 1217.1 | 80417 | — | — |
| registry | repair | transport | 28.489 | 29.580 | 8.332 | 450.6 | 9.772 | 9.818 | 1258.2 | 83900 | +1615.0 | 0/5 |

Using the earlier theorem took longer in **all ten pairs**, even with a cheaper proposal stage. It added a median of 2.371 s on the join and 1.615 s on the literal. Each proof depended on 1,628 declarations instead of 1,587. The join handoff grew by 3,884 bytes and the literal by 3,483 bytes. Use this path when the reviewer wants an explicit relation between the readings. The measured cost favors sending the new proof on its own when that is sufficient.

## Five paths through the same edits

[The feedback study](feedback.py) runs prewritten edits. Its [raw data](feedback.jsonl) use the same four public tasks and five rounds of cyclic rotation. The CLI routes already have the final source or pair. The editor routes open the old proof and diagnose a change. Lean gets the new expected type in a scratch assertion. Entalith gets the changed model and a separate comparison against the selected questions. Both Entalith editor routes request a comparison. **Proposal** times this request including generation where enabled. The ordinary route requires no proposed edit or counterexample. The generated route either applies one edit or extracts a pair. These interventions differ. The goal is to expose the cost of useful feedback. No participant had to write a solution here.

Each editor trial opens a new headless Neovim process and a real language server. [Initialization of the prepared dependencies](setup.json) is a separate cost. **Edit** includes startup, diagnostics, saving, shutdown and copying the handoff source. Changed and proposal times are included in that interval. The initial feedback clocks have different starting points. [The Lean driver](lean.lua) waits on a specific document version and tests the error on the added assertion. [The Entalith driver](editors.py) waits for the offending obligation, checks the changed reading and verifies the saved bytes.

Every route verifies the stale source in a separate process even if the editor just diagnosed it. For positive answers the receiver independently rechecks the proof with the same library, statement, goal and policy. The direct route compiles reviewed Lean code. Entalith accepts data and a packet. For losses **all five** use the same [arithmetic pair checker](../application/pair.py), unlike the conflict packet comparison above.

Differences use the corresponding CLI for each ordinary editor, direct Lean for the Entalith CLI, and Entalith with the editor for generation. They are medians of paired elapsed differences. A negative number favors the listed route. These times establish neither a speedup from writing less proof nor a cost for reading generated suggestions.

| Program | Edit | Arm | Total s | Maximum s | Edit ms | Changed ms | Proposal ms | Stale s | Issue s | Recipient s | Δ ms | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | loss | lean | 7.016 | 8.110 | 0.4 | — | — | 6.881 | 0.068 | 0.066 | — | — |
| join | loss | lean-editor | 7.671 | 8.200 | 637.0 | 211.2 | — | 6.906 | 0.068 | 0.066 | +665.5 | 0/5 |
| join | loss | ent | 8.519 | 8.772 | 0.4 | — | — | 8.381 | 0.068 | 0.067 | +1420.7 | 0/5 |
| join | loss | ent-editor | 9.460 | 9.648 | 870.7 | 109.1 | 112.3 | 8.377 | 0.068 | 0.066 | +906.0 | 0/5 |
| join | loss | ent-generate | 9.389 | 9.732 | 861.0 | 112.4 | 107.0 | 8.393 | 0.067 | 0.066 | +14.8 | 2/5 |
| join | repair | lean | 20.794 | 23.631 | 0.4 | — | — | 6.982 | 6.877 | 7.121 | — | — |
| join | repair | lean-editor | 21.730 | 23.514 | 849.6 | 211.6 | — | 6.969 | 7.018 | 7.040 | +876.0 | 1/5 |
| join | repair | ent | 25.410 | 27.316 | 0.4 | — | — | 8.317 | 8.604 | 8.660 | +4649.8 | 0/5 |
| join | repair | ent-editor | 26.918 | 27.226 | 1155.0 | 110.4 | 108.3 | 8.254 | 8.623 | 8.714 | +1078.3 | 1/5 |
| join | repair | ent-generate | 26.529 | 27.426 | 1010.4 | 108.1 | 108.7 | 8.328 | 8.740 | 8.621 | +96.3 | 2/5 |
| registry | loss | lean | 7.024 | 7.158 | 0.3 | — | — | 6.883 | 0.068 | 0.066 | — | — |
| registry | loss | lean-editor | 7.540 | 7.635 | 614.1 | 210.9 | — | 6.799 | 0.067 | 0.065 | +544.3 | 0/5 |
| registry | loss | ent | 8.341 | 8.636 | 0.4 | — | — | 8.210 | 0.069 | 0.065 | +1346.2 | 0/5 |
| registry | loss | ent-editor | 9.160 | 9.331 | 859.0 | 108.4 | 108.6 | 8.175 | 0.066 | 0.065 | +855.2 | 0/5 |
| registry | loss | ent-generate | 9.242 | 9.360 | 869.0 | 111.2 | 110.6 | 8.241 | 0.067 | 0.066 | +69.1 | 1/5 |
| registry | repair | lean | 20.349 | 20.973 | 0.3 | — | — | 6.767 | 6.801 | 6.829 | — | — |
| registry | repair | lean-editor | 21.308 | 21.970 | 827.9 | 208.6 | — | 6.831 | 6.805 | 6.866 | +997.9 | 0/5 |
| registry | repair | ent | 25.393 | 25.617 | 0.5 | — | — | 8.258 | 8.560 | 8.497 | +5041.1 | 0/5 |
| registry | repair | ent-editor | 26.664 | 26.959 | 968.0 | 103.2 | 105.2 | 8.329 | 8.509 | 8.493 | +1395.4 | 0/5 |
| registry | repair | ent-generate | 26.520 | 26.641 | 996.6 | 109.0 | 100.1 | 8.231 | 8.635 | 8.522 | -268.5 | 3/5 |

On the two repairs the direct CLI was faster in every pair. The median paired differences for Entalith were +4.650 s for the join and +5.041 s for the literal. The loss path had the same pair checker at each end. The stale check accounts for most of the difference there. The separate direct driver has a smaller import set. Entalith also checks its source language and reconstructs a packet on success. These observations charge the actual paths and cannot assign all of a difference to one component.

The generated arm applied ten proposals on repairs and returned ten conflicts on losses. No offered change was discarded in this script. The workload supplied the model and had no uncertain user choices. Generation beat the ordinary Entalith editor on only eight of twenty matched totals. The diagnostic clocks describe different operations. Compare them within a client with the [separate paired editor study](../editor/README.md).

## When setup is recovered

These are cumulative differences in seconds for matched work on each application. Negative values mean the first route has cost less so far. Each alternative pays for its own required preparation once. Both ordinary CLI conditions start without editor products. The repair tools require a prepared analyzer. The 0.8 comparison includes only the repair in each round because the two losses had different verification obligations. All other rows include both the repair and the loss per round. Compare prefixes after both arms have completed the same work. A lead must last through the fifth round. A dash means the observed sequence ended without a lead.

These are sums of observed independent runs, with a separate preparation measurement. They do not model a long-lived editor or compiler service. Every fresh proof still pays its own verification cost. Treat the preparation times as single observations. Do not extrapolate a crossover beyond the recorded workload.

| Program | Route vs reference | Setup Δ s | Round 1 | 2 | 3 | 4 | 5 | Ahead through end from |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| join | rebuild vs previous | +0.835 | +1.068 | +1.792 | +1.362 | +1.107 | +1.469 | — |
| join | translate vs rebuild | +0.000 | -0.705 | -1.570 | +0.745 | +1.217 | -4.811 | 5 |
| join | witness vs rebuild | +0.000 | +0.379 | -0.328 | -0.239 | -0.042 | -8.543 | 2 |
| join | lean-editor vs lean | +2.112 | +2.660 | +4.348 | +5.813 | +7.002 | +8.024 | — |
| join | ent vs lean | +0.000 | +5.451 | +11.518 | +17.708 | +24.058 | +29.083 | — |
| join | ent-editor vs ent | +24.554 | +25.151 | +26.975 | +29.025 | +31.009 | +33.542 | — |
| join | ent-generate vs ent-editor | +0.000 | -0.783 | -0.613 | -0.769 | -0.788 | -0.093 | 1 |
| join | ent-generate vs lean-editor | +22.443 | +27.160 | +33.531 | +40.151 | +47.277 | +54.508 | — |
| registry | rebuild vs previous | +0.835 | -0.086 | -0.555 | -0.153 | -0.377 | +0.883 | — |
| registry | translate vs rebuild | +0.000 | -0.472 | +0.006 | +0.130 | +0.762 | -1.592 | 5 |
| registry | witness vs rebuild | +0.000 | +0.025 | +0.036 | -0.385 | +0.559 | -1.836 | 5 |
| registry | lean-editor vs lean | +2.112 | +3.712 | +5.217 | +6.588 | +8.226 | +9.700 | — |
| registry | ent vs lean | +0.000 | +6.653 | +12.968 | +19.437 | +25.758 | +31.751 | — |
| registry | ent-editor vs ent | +24.554 | +26.909 | +28.415 | +30.576 | +33.048 | +34.319 | — |
| registry | ent-generate vs ent-editor | +0.000 | -0.338 | -0.014 | -0.306 | -0.428 | -0.022 | 1 |
| registry | ent-generate vs lean-editor | +22.443 | +29.512 | +36.151 | +43.120 | +50.153 | +56.347 | — |

Preparing Lean for the editor took 2.112 s and 1,339,544 bytes. Preparing the Entalith analyzer took 24.554 s and 33,330,182 bytes, up from 23.720 s and 31,343,889 bytes for 0.8. Neither Entalith CLI sequence recovered its time difference against the direct CLI. With the editors and generation, the five-round excess over the Lean editor reached 54.508 s on the join and 56.347 s on the literal. Generating saved a cumulative 93 ms and 22 ms over ordinary Entalith editing. The very small totals and mixed individual results warrant no recommendation on speed. The witness and translation leads also depend on the last round.

## Repeat the comparisons

Inspect both trusted releases and the direct Lean study before running it. Follow [the upgrade instructions](../../docs/VALIDATION.md#reproduce-eight-migrations) to obtain `work` and `work/previous`. Use the pinned tools and [Neovim](../editor/README.md#repeat-the-checks) on the search path. First check the published numbers.

```sh
study=experiments/maintenance
python3 -ISB "$study/baseline.py" "$work/previous" --check
python3 -ISB "$study/costs.py" --check
python3 -ISB "$study/feedback_report.py" --check
python3 -ISB "$study/phases.py" --check
python3 -ISB "$study/followup.py" --check
```

Allow time for hundreds of fresh processes. Use distinct empty destinations for new measurements. Machine controls require Python with the Unix `resource` module.

```sh
python3 -ISBu "$study/versions.py" "$work/previous" "$work/pairs.jsonl"
python3 -ISBu "$study/feedback.py" "$work/servers" --previous "$work/previous"
python3 -ISBu "$study/repairs.py" "$work/issued.jsonl" --prepared "$work/servers/entalith" \
  --previous "$work/previous" --previous-prepared "$work/servers/previous"
python3 -ISBu "$study/feedback.py" "$work/servers" --out "$work/editors.jsonl"
python3 -ISBu "$study/repairs.py" --maps --prepared "$work/servers/entalith" "$work/transfers.jsonl"
python3 -ISB "$study/costs.py" --pairs "$work/pairs.jsonl" --repairs "$work/issued.jsonl" \
  --maps "$work/transfers.jsonl"
python3 -ISB "$study/feedback_report.py" --input "$work/editors.jsonl" --setup "$work/servers/setup.json" \
  --repairs "$work/issued.jsonl"
python3 -ISB "$study/phases.py" --prepared "$work/servers/entalith" \
  --input "$work/phases.jsonl" --repairs "$work/issued.jsonl"
```

For amortization of compiler setup compare [successive edits](../session/README.md#successive-reviews), [batches, proof sharing and prior packets](../projects/README.md#what-paid-for-itself) and a separate recipient. Keep [outside maintenance](HUMAN.md) as a different endpoint.
