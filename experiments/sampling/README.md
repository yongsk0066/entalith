# When does an unfinished search suffice?

After seeing `00`, a reader has two candidates left. One carries the same byte and the other carries `11`. An upper bound that eliminates the rival lets a reviewer confirm `00` while the first candidate is still in the queue. [Try the proof](../../docs/SAMPLING.md) with only Python and Lean.

The experiment asks how often a sound bound leaves a valid decision open. We fixed the [primary comparison](PROTOCOL.md) before the implementation. The [directional follow-up](FOLLOWUP.md) was selected after examining the grid. Both use the same goals. This second comparison has no independent holdout.

## How many confirmations are lost

**Measured.** Fix the first two candidates and vary the rival's two whole-code inputs from 8 through 12 and each ideal by −1, 0 or 1 quarter code. The 225 independent files all request `unique 00` at exposure 17 with observed return 20. A separate engine filters each list by actual returns. Of the 225 goals, 144 are true and 81 have competing outputs. Retaining only the exact hits in the upper set with the **same first witness** would confirm all 144.

| Route | Correct | False | Open | Rejected | Invalid | Lost of 144 |
| --- | --- | --- | --- | --- | --- | --- |
| Complete | 144 | 0 | 0 | 81 | 0 | 0 (0.0%) |
| Direct | 144 | 0 | 0 | 81 | 0 | 0 (0.0%) |
| Symmetric | 102 | 0 | 123 | 0 | 0 | 42 (29.2%) |
| Directed | 137 | 0 | 88 | 0 | 0 | 7 (4.9%) |

Each row totals 225 before the final column. Correct and false count approvals of the requested proposition. Lost confirmations count true claims left unapproved. Complete exploration observes both bytes on the 81 negative cases. Direct exclusion finds a feasible rival. Both reject the requested unique answer. The two early routes can leave that answer open even on a false claim. A pending rival supplies no conflict witness.

The symmetric screen loses 42 valid confirmations. Keeping the direction of rounding recovers 35. The [comparison script](precision.py) checks every prediction against replay and separates the last seven losses into two classes.

| Number | Rival input sum | Ideal mean in eighths | Returned half codes | Why it stays pending |
| ---: | ---: | ---: | ---: | --- |
| 3 | 18 | 74 | 18 | The upper endpoint 74 + 6 touches 80 |
| 4 | 21 | 82 | 22 | The lower endpoint 82 − 2 touches 80 |

Return 20 means 80 eighths. These two groups touch the closed band at an endpoint but both miss in the engine. [The edge tests](../../tests/Sampling.lean) include both kinds of false possibility and calibrated examples where tightening either global limit would be unsound. The [proof](../../docs/SEMANTICS.md#a-bound-in-eighths-of-a-code) applies over the whole stated domain. The measured loss rates apply only to this selected grid.

## What if only the endpoints change

On the calibrated domain the sampler always returns an even number of half codes. On this program [19, 21] and [20, 20] both admit exactly 20. In the [loose example](../../contracts/sampling/loose.ent) the rival's directed interval is [82, 90] in eighths. It overlaps the expanded band [76, 84] at 82–84. None of those numbers is a multiple of eight. An interval test alone used to leave the decision open. The [spacing test](../../library/Quantitative.lean) with directed error rules out that rival in either band. A symmetric interval still admits 80.

**Secondary check.** We selected these windows after studying the fixed grid. For each even return c from 0 to 510 take one witness with both inputs equal to c/2 and byte `a5`. Give one rival byte `7c` and vary it over all 586,756 calibrated tuples. Compare [c, c] with [c−1, c+1] clipped to the domain. Each row covers 150,209,536 combinations. The 586,756 cases with two outputs per row must all retain the rival. Both screens did. The counts in the last four columns are true unique answers left open.

| Window | True unique | Nearest rivals | Symmetric misses | Directed misses | Symmetric without spacing | Directed without spacing |
| --- | --- | --- | --- | --- | --- | --- |
| Point | 149,622,780 | 1,173,492 | 358,404 | 65,025 | 358,404 | 65,025 |
| Expanded | 149,622,780 | 1,173,492 | 358,404 | 65,025 | 945,150 | 651,777 |

Nearest rivals return exactly two half codes away from c. All misses with the spacing test lie in this subset. The directed screen misses 5.54% of these close cases and 0.043% of all true unique answers. The corresponding symmetric fractions are 30.54% and 0.240%. The counts describe a finite population. No distribution of physical measurements is assumed.

[Python](bands.py) groups rivals by ideal sum and return, preserving multiplicity. It uses the engine table when supplied and the integer formula otherwise. The [Lean test](../../tests/Bands.lean) checks both screens at 512 windows and one calibrated representative of each of 2,041 ideal sums. Each decision depends only on that sum for fixed screen and band. All 2,089,984 decisions agree with the independent check. The [replay suite](../../tests/sampling_cases.py) also checks six changes including [19, 21], an odd singleton and two incorrect survivor lists. The population counts are computed from the screen decisions. Only submitted contracts go through proof replay.

The [separate continuation study](../../docs/REUSE.md#a-proof-that-can-travel) transports an answer to a wider band and refutes the same answer on an empty return set. Its 14 roots are outside the released driver and the measured grid.

### All observation bands

The [full sweep](bands.py) tests every closed band with integer endpoints between 0 and 510, including odd singletons. For each possible return in isolation, Python enumerates the ideal sums compatible with each error bound. The expected row for a band is the union of those rows over its even codes. Every actual hit in the engine table must survive both screens.

The runner compiles [the same Lean driver](../../tests/Bands.lean) and the two reviewed arithmetic modules with the pinned toolchain. It streams one row per band and compares every byte. All 130,816 bands × 2,041 ideal sums × 2 screens agreed, covering 533,990,912 decisions with no lost hits. This native comparison checks implementation behavior. The [general proof](../../docs/SEMANTICS.md#which-values-can-be-returned) establishes the exclusion rule used by the kernel.

## What the routes cost

| Route | Source bytes | Charges | Median packet bytes | Median batch seconds | Median fresh CLI seconds |
| --- | --- | --- | --- | --- | --- |
| Complete | 951–967 | 6 | 161,656.0 | 13.359 | 13.382 |
| Direct | 375–377 | No schedule | 137,382.5 | 10.991 | 12.991 |
| Symmetric | 808–812 | 4 | 158,715.5 | 13.241 | 13.213 |
| Directed | 807–811 | 4 | 158,713 | 14.392 | 13.183 |

**Measurement method.** The [recording](results.json) uses Lean 4.36.0, Python 3.15.3 on Apple Silicon, macOS 27.3. No other Entalith benchmark or test suite ran during these trials. Other desktop work continued under varying load. One temporary workspace staged the reviewed driver in 17.2507 seconds. Each batch then checked 15 submissions of one route, sharing startup and compilation. The order rotated across 15 batches per route. Batch time includes request capture, process startup, kernel replay and reading the reports. It excludes generating test data and serializing completed packets. Source sizes are ranges across all submitted cases. Packet medians include only approved cases. Rejected and open cases have no packet.

The last column measures a separate experiment on the original [reader goal](../../goals/sampling/reader.json). Four rotations place each route once at each position. Each measurement invokes `verify --json --bundle` for one proof in a fresh process and workspace. It includes module compilation, replay and packet creation. OS caches stay available. The [recording](results.json) also contains the sizes and digests of these four repeatable packets. The direct route uses the fewest source and packet bytes. A smaller reservation count cannot guarantee a faster kernel check or less author effort.

Charges count reservations including the cancellation in each scheduled fixture. Complete search spends six. Both early routes spend four and can leave work pending. Direct exclusion checks the list without a scheduler. Building a credible list of alternatives and linking it to the intended application are outside these costs.

## Rebuild the programs

Use Node.js with the Wasm API, rustup and the [pinned Lean installation](../../docs/AUDIT.md#prepare-once). The local measurement used Node.js 26.15.0. From the repository root run the following commands with a new output directory. The [builder](engine.mjs) uses Cargo offline after the toolchain is present.

```sh
work=$(mktemp -d)
rustup toolchain install 1.100.0 --profile minimal --target wasm32-unknown-unknown --no-self-update
node experiments/sampling/engine.mjs "$work/engine"
```

The [crate](pair_mean.rs) exports `pair_mean`. The builder removes the rounding increment for one negative control and compiles [a second Rust function](read_pair.rs) called `read_pair`. It also assembles three variants of the first image with a fixed module header. Each program is instantiated by the engine. The Lean proofs start from the actual byte sequence through the restricted [binary grammar](../../docs/TARGET.md#supported-binary-grammar). No compiler proof is assumed.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `pair_mean.wasm` | 68 | `fb9f933088207455fd2eb06945b7c2d2bc11434b248f1cf35e4399a71831666c` |
| `floor.wasm` | 65 | `aff5e386d632eea80d1708c0deb9abda3cd9746f3f35d18ef6718f832750a610` |
| `sensor.wasm` | 67 | `10ba535e50bda5ac3dcf7852a6e1e3050b8bcea2a0c2f368219482e2acc97f8e` |
| `swapped.wasm` | 68 | `23c213b618b5682e02622884a0fe830949a9c49269f7b7464086db7af3a6c23c` |
| `wrapped.wasm` | 71 | `26f1840d0c031bf602d626ed51e31ab941e15b42d6356b2a31901239b25cc50c` |
| `outside.wasm` | 71 | `23715f1802cf720b275bb37b60468f6ca46049bacfcf1096f98a058a87701782` |

Node.js 26.15.0 and Bun 1.4.3 reproduced the same files and oracle. The two rounded exports and the three assembled variants agree with twice the rounded mean on all 65,536 byte pairs. The original memory filled with `a5` remained unchanged. Removing the increment changes 32,768 returns. The engine also compares 586,756 admissible tuples including both ideal readings. An absolute error of six eighths occurs 32,512 times.

The [implementation proof](../../docs/SEMANTICS.md#from-bytes-to-possible-worlds) checks an expression recovered from the selected bytes. Any replacement fails the original digest check. Under a fresh goal naming the actual digest, the outcomes distinguish these cases.

| Image | Change | Result |
| --- | --- | --- |
| `swapped` | Read y before x | Accepted |
| `wrapped` | Compute `510 & ((x − 1) + (y + 2))` with 32-bit wraparound | Accepted |
| `sensor` | Clear just the low bit, including higher bits in the result | Accepted under byte calibration. On input (256, 256) it returns 512 while the reference returns 0 |
| `floor` | Remove the increment | Rejected. The bias is wrong |
| `outside` | Append `i32.const 0` and `i32.xor` | Rejected. This equivalent implementation exceeds the supported arithmetic |

### Program variants

The [generator](variants.mjs) builds 156 addition trees from permutations and groupings of the operands. The constant 1 can be a single literal, −1 + 2 or −26 + 27. For every tree, place each of six masks on the left and on the right, then add a thirteenth version that appends XOR with zero. The engine compares each distinct program against the rounded mean on every byte pair, totaling 132,907,008 calls.

[Lean](../../tests/MaskedGrid.lean) receives just the images and test points. It checks recognition and reports the separate executable evaluator's return on eleven pairs per program, including three beyond the calibration domain. [The test](../../tests/test_sampling.py) compares those results with the engine. All 22,308 returns agree. Recognition accepts the 1,248 variants with masks 510, −2, 1022 and 3070. Masks 254 and 511 yield 624 differing implementations, all refused. The remaining 156 give the right values but use an unsupported instruction. These are decoder and evaluator comparisons. The six files above also exercise independent review goals and proof replay.

## Repeat the checks

Use the directory from [the build](#rebuild-the-programs). The first command can also run without `--engine`, using the reference bytes and skipping the build and variant checks. Use a new destination file for each precision run.

```sh
python3 -ISB tests/test_sampling.py --engine "$work/engine"
python3 -ISB experiments/sampling/bands.py "$work/engine"
python3 -ISB experiments/sampling/precision.py "$work/engine" "$work/precision.json" --check
python3 -ISB experiments/sampling/report.py --check
python3 -ISB experiments/sampling/report.py --data "$work/precision.json"
```

[The tests](../../tests/test_sampling.py) compile separate Lean files into the temporary workspace after staging the reviewed modules. The proof reader cannot call the hand-written [reference](Reference.lean). [The type comparison](../../tests/SamplingReplay.lean) checks it directly against translated goal expressions in a fresh kernel. [The transaction comparison](../../tests/search_oracle.py) enumerates all reachable states for the chosen alphabet, three credits and three candidates. Its 83,328 attempts include wrong epochs, owners, serials, heads and work results. See [validation](../../docs/VALIDATION.md#sampling-controls) for scope.

The precision run checks all 900 decisions, complete prefixes, allowed axioms, frontier contents and charges. The script commits to the ordered input identities and reports by hashing their canonical data. `--check` compares every deterministic field including packet identities. The [table check](report.py) checks the review, counts and published tables. To record a new review, omit `--check` on the precision run, inspect all differences and retain the compact result in `results.json`. Raw reports and binaries stay outside the checkout.

## Transfer to a sensor

A [second goal](sensor.json) uses four unsorted identifiers, the `read_pair` export at epoch 91, a closed band [201, 202] and status byte `a5`. It requires no challenge registration or library edit. Reproduce the [transfer](transfer.py) from the repository root after building the images.

```sh
python3 -ISB experiments/sampling/transfer.py "$work/engine" "$work/sensor"
```

The script launches the public commands from outside the checkout. Owner 21 splits and witnesses ID 43 with return 202, then pauses. Owner 17 resumes the saved events and narrows the remaining group to ID 8. The first draft made one evaluator call. Resuming made none. The early proof spends three charges out of seven. An exhaustive draft makes four calls with returns 202, 202, 204 and 186. Both and direct exclusion verify at the same goal. Changing the claimed 202 to 200 fails at the witness. The producer refuses a stale pause, a changed budget, reordered candidates, a different epoch, a switched screen and an unpaused history.

The [same script](transfer.py) also changes the population and budget. With a disjoint band, a single `narrow` removes all four candidates without an evaluator call. With an impossible first candidate and two matching candidates, three reservations and one call suffice. Finally, 16 candidates, two interruptions and 31 reservations produce 66 events. Each candidate is called exactly once in that complete draft. The verifier replays the whole history.

A fresh process audits the early packet with just the independent goal and embedded inputs. Another compares the actual source and binary. The trial demonstrates transfer to a different supplied model under the same calibrated arithmetic and a different mask. It cannot stand in for an independent author, an unrelated implementation or a hardware study.

## Editor and offline checks

Use the [client setup](../editor/README.md#repeat-the-checks) for Neovim or VS Code. The reference command requires no editor. In a new `work` directory run the commands for the clients being tested.

```sh
bin/entalith-lsp prepare --prepared "$work/frontend"
python3 -ISB experiments/sampling/clients.py reference "$work/cli.json"
python3 -ISB experiments/sampling/clients.py neovim "$work/nvim" \
  --prepared "$work/frontend" --reference "$work/cli.json"
npm ci --prefix editors/vscode --ignore-scripts --no-audit --no-fund
python3 -ISB experiments/sampling/clients.py vscode "$work/code" \
  --prepared "$work/frontend" --reference "$work/cli.json"
```

[The test](clients.py) drives the actual client APIs with explicit file selections. Neovim 0.13.0 on macOS arm64 and VS Code 1.150.0 in an isolated Ubuntu 24.04 arm64 desktop each agreed on 15 complete CLI reports. These cover [ten reader fixtures](../../docs/SAMPLING.md#change-the-evidence-or-the-question), the two sides of a schedule edit, a changed image at the same path and two independent audits after shutdown. Both reported the pause and the refutation at 18:3–15, the loose bound at 21:3–42 and the stale epoch at 25:16–18. Positions are one-based with exclusive ends. We also checked offline highlighting, declaration lookup, completion and the hover states around cancellation and narrowing.

The client test also changes `keep 2;` to `keep 2 3;` under the original goal, screen and Wasm bytes. It checks refusal, a single unapproved [edit](../../docs/REPAIR.md#repair-one-narrowing-step), no disk write before saving and fresh approval after saving. [Two additional replay roots](../../library/search/Retention.lean) show uniqueness of the retained IDs and preservation of the issued count, ownership discipline and invariant for that transition. [Ten concrete edits](../../tests/test_repair.py) cover two screens, missing, extra, duplicated and mistyped IDs, an empty result, a later observation, tabs and CRLF. The [independent classifier](../repair/Examples.lean) treats only the contents of the survivor field as editable on a schedule.

The [sampling CI job](../../.github/workflows/verification.yml) runs the build, replay controls, transfer and Neovim checks on Ubuntu. The precision job repeats the 225-goal comparison. The VS Code host run is separate.
