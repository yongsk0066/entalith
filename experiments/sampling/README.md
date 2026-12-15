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

## What the routes cost

| Route | Source bytes | Charges | Median packet bytes | Median batch seconds | Median fresh CLI seconds |
| --- | --- | --- | --- | --- | --- |
| Complete | 951–967 | 6 | 161,028.0 | 22.850 | 15.339 |
| Direct | 375–377 | No schedule | 137,568.5 | 18.374 | 14.929 |
| Symmetric | 808–812 | 4 | 158,088.5 | 21.629 | 16.117 |
| Directed | 807–811 | 4 | 158,086 | 21.742 | 17.455 |

**Measurement method.** The [recording](results.json) uses Lean 4.36.0, Python 3.15.3 on Apple Silicon, macOS 27.3. Other builds and checks ran on this machine. One temporary workspace staged the reviewed driver in 16.7887 seconds. Each batch then checked 15 submissions of one route, sharing startup and compilation. The order rotated across 15 batches per route. Batch time includes request capture, process startup, kernel replay and reading the reports. It excludes generating test data and serializing completed packets. Source sizes are ranges across all submitted cases. Packet medians include only approved cases. Rejected and open cases have no packet.

The last column measures a separate experiment on the original [reader goal](../../goals/sampling/reader.json). Four rotations place each route once at each position. Each measurement invokes `verify --json --bundle` for one proof in a fresh process and workspace. It includes module compilation, replay and packet creation. OS caches stay available. The [recording](results.json) also contains the sizes and digests of these four repeatable packets. The direct route uses the fewest source and packet bytes. A smaller reservation count cannot guarantee a faster kernel check or less author effort.

Charges count reservations including the cancellation in each scheduled fixture. Complete search spends six. Both early routes spend four and can leave work pending. Direct exclusion checks the list without a scheduler. Building a credible list of alternatives and linking it to the intended application are outside these costs.

## Rebuild the programs

Use Node.js with the Wasm API, rustup and the [pinned Lean installation](../../docs/AUDIT.md#prepare-once). The local measurement used Node.js 26.15.0. From the repository root run the following commands with a new output directory. The [builder](engine.mjs) uses Cargo offline after the toolchain is present.

```sh
work=$(mktemp -d)
rustup toolchain install 1.100.0 --profile minimal --target wasm32-unknown-unknown --no-self-update
node experiments/sampling/engine.mjs "$work/engine"
```

The [crate](pair_mean.rs) exports `pair_mean`. The builder also removes the rounding increment for one negative control and independently builds another export of the same arithmetic called `read_pair`. Each program is instantiated by the engine. The Lean proofs start from the actual byte sequence through the restricted [binary grammar](../../docs/TARGET.md#supported-binary-grammar). No compiler proof is assumed.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `pair_mean.wasm` | 68 | `fb9f933088207455fd2eb06945b7c2d2bc11434b248f1cf35e4399a71831666c` |
| `floor.wasm` | 65 | `aff5e386d632eea80d1708c0deb9abda3cd9746f3f35d18ef6718f832750a610` |
| `sensor.wasm` | 68 | `f2e889019d9d094ba27cd895fb2eb16d6c7b874a1bfdd8fe46237506e10e2f82` |

Both rounded exports agree with twice the rounded mean on all 65,536 byte pairs. The original memory filled with `a5` remained unchanged. Removing the increment changes 32,768 returns. Under the original digest the altered file fails before proof checking. Under its own digest it type-checks but fails calibration because the decoded body differs. The engine also compares 586,756 admissible tuples including both ideal readings. An absolute error of six eighths occurs 32,512 times.

## Repeat the checks

Use the directory from [the build](#rebuild-the-programs). The first command can also run without `--engine`, using the reference bytes and skipping the independent build check. Use a new destination file for each precision run.

```sh
python3 -ISB tests/test_sampling.py --engine "$work/engine"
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

The script launches the public commands from outside the checkout. Owner 21 splits and witnesses ID 43 with return 202, then pauses. Owner 17 resumes the saved events and narrows the remaining group to ID 8. The first draft made one evaluator call. Resuming made none. The early proof spends three charges out of seven. An exhaustive draft makes four calls with returns 202, 202, 204 and 186. Both and direct exclusion verify at the same goal. Changing the claimed 202 to 200 fails at the witness. The producer refuses a stale event, a different screen and an unpaused history.

A fresh process audits the early packet with just the independent goal and embedded inputs. Another compares the actual source and binary. The trial demonstrates transfer to a different supplied model under the same arithmetic. It cannot stand in for an independent author, an unrelated implementation or a hardware study.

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

[The test](clients.py) drives the actual client APIs with explicit file selections. Neovim 0.13.0 on macOS arm64 and VS Code 1.150.0 in an isolated Ubuntu 24.04 arm64 desktop each agreed on 12 complete CLI reports. These cover [nine reader fixtures](../../docs/SAMPLING.md#change-the-evidence-or-the-question), a changed image at the same path and two independent audits after shutdown. Both reported the pause at 18:3–15, the loose bound at 21:3–42 and the stale epoch at 25:16–18. Positions are one-based with exclusive ends. We also checked offline highlighting, declaration lookup, completion and the hover states around cancellation and narrowing.

The [sampling CI job](../../.github/workflows/verification.yml) runs the build, replay controls, transfer and Neovim checks on Ubuntu. The precision job repeats the 225-goal comparison. The VS Code host run is separate.
