# Reviewing a second edit

The author changes how the program is justified. Can the reviewer reuse any work without accepting an obsolete result? Try the [session walkthrough](../../docs/SESSION.md) or start with a contract that needs no Lean edits.

## Five layouts one answer

A decoder must return seven flags under five possible layouts. Each layout constrains two halves of a 32-bit word by 16 parity equations. Each lower half determines its upper half. Internal bits still vary. A pair of those variations cancels when the public flags are computed.

```sh
work=$(mktemp -d)
python3 -ISB experiments/session/flags.py "$work/test" --check
bin/entalith audit "$work/test/flags.vproof" --source "$work/test/flags.ent" \
  --expect "$work/test/flags.json"
```

Read [the generator](dense.py) and inspect those two input files. The contract uses 16,384 bytes and 256 records. Its [independent checker](flags.py) enumerates **327,680** layout and word pairs. Each layout has 128 distinct intermediate values. Every permitted word gives `1010101`, written in the language's column order. The session verifies a six-step derivation and a separate process audits the [recorded packet](flags.json). The check uses public commands and file formats only.

Now inspect `changed.ent` and `changed.json`. One projection bit changes on both sides. In the first layout `b6900000` and `b6910001` now give `1010101` and `0010101`. The requested guarantee has become false. The session restores the compiler products and rejects the proof. It creates no second packet. The prior packet also fails against the revised inputs. The command below deliberately exits with code 1.

```sh
bin/entalith verify "$work/test/changed.ent" --expect "$work/test/changed.json"
```

A [separate program change](../status/README.md#review-an-in-place-rebuild) tests a Rust crate. The five-layout example here is a synthetic test of an existing interpretation under change. It demonstrates how to state and break a guarantee with ordinary inputs. It cannot establish the accuracy of a physical decoder or the cost of learning Entalith. The [caller studies](../callers/README.md) separately examine integration with an existing project.

## Successive reviews

[The protocol](PROTOCOL.md) fixes the primary workload. [The input generator](workload.py) makes 15 edits covering 12 distinct submissions, including a changed event with a new goal, an incomplete schedule, a retyped reader, a wrong exposure and a change of line endings. Ten requests issue packets. The sequence alternates forward and backward. The [timer](measure.py) rotates the five arms through all five positions and runs each in a separate Python process. No thresholds are imposed on CI machines.

- **clean** starts the ordinary CLI from source for each request.
- **session** sends one request at a time to `bin/entalith session --json`, including startup, building imports, installing the private trees, checking them and closing the process.
- **linked** builds a native [driver](native.py) with `leanc -O0` and the shared Lean runtime. It uses the same private store and launches a new copy of the executable for each request. This experimental Python harness calls the internal API. Its build includes C generation and linking. It adds trust in the linker, loader and local executable build. It provides no reusable distribution.
- **groups** knows the workload in advance and runs eight existing same-goal CLI batches. Answers are checked in each batch's request order and matched back to the original labels.
- **mixed** knows all questions in advance and submits them to the internal source-based driver in a single build. The last two controls compare reports only. Neither issues packets. Neither measures feedback while editing.

[The recording](review.jsonl) includes the protocol hash, input identities, baseline report and packet digests, completion order, cumulative microseconds at each reply or batch and total time through shutdown. Each timed run loads the same comparison bytes before the clock starts. The timer includes input acquisition, checking, comparison and any issuance. It excludes installation, fixture materialization, baseline creation, parent harness startup and final disposal of the outer test directory. A batch reply cannot supply an earlier edit on demand.

Time pairs give median / nearest-rank p95. The first-reply comparison uses the difference within each round, with positive values indicating extra delay. The largest delay is zero if every first reply is at least as fast as clean replay. Total and first result each have five observations per arm. Later results pool 70 consecutive differences per sequential arm. Peak memory is the maximum observed `ru_maxrss` for the timing process and separately for its waited-for children, in MiB. Neither value measures a simultaneous whole process tree. A win means a strictly lower paired total for the first named arm. Speedup is the median of the five within-round ratios. Break-even is the first result after which every remaining cumulative time, including that result, is strictly lower.

| Arm | Total s | First result s | Later results s | Peak parent / children MiB |
| --- | ---: | ---: | ---: | ---: |
| clean | 180.51 / 185.18 | 11.92 / 12.28 | 11.85 / 13.21 | 30.3 / 1231.2 |
| session | 32.48 / 37.13 | 11.82 / 14.71 | 1.61 / 1.96 | 30.5 / 1229.0 |
| linked | 28.58 / 30.36 | 15.90 / 17.17 | 1.01 / 1.29 | 58.6 / 856.0 |
| groups | 97.86 / 102.41 | batch | batch | 32.9 / 1230.7 |
| mixed | 18.76 / 19.35 | batch | batch | 37.1 / 1230.9 |

| Pair | Wins | Paired median speedup | Break-even by round |
| --- | ---: | ---: | --- |
| session vs clean | 5/5 | 5.48× | 1, 2, 1, 1, 1 |
| linked vs clean | 5/5 | 6.16× | 2, 2, 2, 2, 2 |
| linked vs session | 5/5 | 1.12× | 10, 5, 9, 8, 9 |
| mixed vs groups | 5/5 | 5.24× | batch |

| First reply vs clean | Slower starts | Median difference s | Largest delay s |
| --- | ---: | ---: | ---: |
| session | 1/5 | -0.10 | 2.44 |
| linked | 5/5 | +4.16 | 4.89 |

- Each session compiled 52 imports and restored 688 out of 740 required across the 15 requests.
- Session build in a separate run took 10.67 / 10.94 s.
- Native build and link took 14.48 / 15.79 s.
- Independent audit of reader took 12.21 / 14.48 s.
- Independent audit of early took 12.27 / 13.15 s.

**Use a session for successive edits.** Across five pairs on an Apple M2 Max with macOS 27.3, Python 3.15.3 and Lean 4.36.0, the median total fell from 180.51 to 32.48 seconds. The median of the five paired speedups was 5.48×. Cumulative time was lower by the second reply in every pair. A session starting with the reader built 52 imports. A session starting with the early stop built 48 and added four on the second request. The entry point still ran 15 times. The session skipped no proof checks. A recipient's clean audit still paid for a build.

**Keep the ordinary CLI for one submission.** First replies for the session were close to clean in four pairs but 2.44 seconds slower in the other. The native control had the lowest total of the three sequential paths and beat the session consistently by replies 5–10, depending on the round. It started slower than clean every time. Its 1.12× median advantage over the session across the full sequence includes building locally but omits the cost of distributing, maintaining and authenticating another executable. Keep it as a comparison while measuring longer projects.

**Separate batches from editing.** The mixed internal batch had all 15 questions up front and only returned reports. Its 18.76 seconds is a useful target for a future project command. Today's CLI can already check a group of files with one expectation and one image. Use the session if later questions depend on earlier replies or the reviewer needs to issue packets.

All five rounds are included. The host retained OS caches and had other activity, including a separate low-priority kernel check during the second round. The timings describe this workload on this host. They give no general latency bound.

**Isolation and agreement.** All timed answers are compared to complete canonical reports for the same review. Check the actual packet bytes and digest on issue. For audit, first require `AUDITED`, audit mode and the issued digest, then compare with the verification report. [The larger differential study](../../tests/session_matrix.py) compares source-built batches of up to 12 with one fresh verifier process per session request. Each reference family uses a single workspace. The full suite includes pinned upstream objects. After all four comparisons, the test changes one byte in a private copy of an imported Lean source, preserving file size and modification time. The reviewer must detect the change before restoring the old product and retire the store.

| Family | Reports compared | Approved contract packets compared |
| --- | ---: | ---: |
| Registered plans | 87 | — |
| Plans with a test-only review | 15 | — |
| Authored contracts | 144 | 28 |
| Sampling | 90 | 18 |

All 336 reports and 46 eligible packets matched. The [integrity tests](../../tests/test_session.py) also cover changed products, paths, modes, missing files, a replaced manifest, review and toolchain drift, framing errors and a clean recipient. The native control also runs the 144 contract and 90 sampling requests against those references. It uses the same kernel. It cannot catch errors shared by both drivers.

[The transfer check](../../docs/VALIDATION.md#session-controls) moved actual packets between macOS and a network-isolated Ubuntu container. For one local reproduction, [the CLI test](../../tests/test_session.py) gives the recipient a new directory with the lock and its listed sources. It supplies the expected reader separately and compares the complete audit response with the verification response after accounting for mode and status. These results cover the tested controls. Keep the [host assumptions](../../SECURITY.md#review-sessions) in force.

## What can cross a pause

Insert a second `resume`. The interactive controller ignores a refused action, so the final state can be unchanged. The strict history fails at event nine. Even an observer of the **entire** final state can miss this difference.

[The cut laws](Cuts.lean) quantify over every list of events and every split, including the endpoints. Strict success is equivalent to success on both sides through some intermediate state. A refusal comes from the prefix or a successful prefix followed by that refusal in the suffix. The first refusal has a preceding successful history. If a refused step can be inserted between two successful pieces, no predicate on the final interactive state recognizes exactly the strictly successful histories. A concrete duplicate resume instantiates this obstruction.

A `Prefix` is indexed by the image, scene, complete schedule and reached state. It supplies the image link and strict success. Given a successful suffix under the same screen, epoch and budget, a settled lease and the inferred answer, `finish` gives the requested contract. [Fresh replay](Replay.lean) checks eleven roots with 3,096 reachable declarations and only `propext` and `Quot.sound`. It checks the derived type against a separately selected goal. Reusing the old proof at nine other types must give the kernel's declaration type mismatch. Two of those other types have valid new proofs.

[Thirteen actual submissions](changes.json) exercise a different boundary. All have distinct input identities. All twelve edits refuse the original packet. Increasing credits, changing the screening policy or widening the band to 19–21 or 20–22 still permits fresh evidence. Changing epoch, order, image, a pause or a second resume, and reducing credits each cause a refusal. At 20–24 a rival becomes feasible. The old narrowing is rejected, and a new conflict claim succeeds. These are separate controls for type identity, packet identity and semantic validity.

### Cost of checking a continuation

[Generate](check.py) five suffix variants for each history length. Change the owner consistently in the last reservation and submission. Longer histories pad the common part with pause and resume events. For each length, compare a fresh full proof with a proof using an already elaborated prefix theorem. [The timer](Cost.lean) checks equality of the root types, collects dependencies, replays them in a fresh kernel and checks the term. The continuation must include the saved theorem in its closure. The full term must omit it.

[The 45 samples](cost.jsonl) report median / p95 for five observations per row. `save` is a separate measurement of checking the prefix alone. It is already a dependency of `part`, so adding the two times would double count. The timers begin with available proof terms. They exclude parsing, term elaboration, compilation, transport and disk storage. A lower root check measures saved reduction work only.

| Events | Proof | Declarations | Collect ms | Replay ms | Root ms | Total ms |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | full | 3057 | 50.66 / 51.14 | 655.90 / 660.51 | 5.69 / 5.81 | 712.25 / 716.69 |
| 10 | part | 3069 | 51.20 / 51.65 | 660.18 / 663.43 | 2.68 / 3.24 | 713.87 / 717.19 |
| 10 | save | 2702 | 41.64 / 42.98 | 500.19 / 504.14 | 3.37 / 3.63 | 545.46 / 550.00 |
| 64 | full | 3057 | 50.75 / 52.73 | 653.71 / 658.25 | 12.70 / 12.94 | 716.85 / 723.35 |
| 64 | part | 3069 | 50.70 / 51.62 | 665.69 / 667.24 | 2.59 / 2.90 | 718.90 / 720.76 |
| 64 | save | 2702 | 41.79 / 42.14 | 496.73 / 499.11 | 10.56 / 10.73 | 548.85 / 551.40 |
| 124 | full | 3057 | 51.28 / 52.00 | 655.27 / 658.48 | 22.93 / 23.29 | 730.56 / 732.91 |
| 124 | part | 3069 | 50.61 / 52.66 | 676.43 / 723.26 | 2.79 / 3.08 | 729.50 / 776.31 |
| 124 | save | 2702 | 42.03 / 42.82 | 500.62 / 502.42 | 17.81 / 17.92 | 559.72 / 562.66 |

For 124 events the median final term check falls from 22.93 ms to 2.79 ms. The continuation adds 12 declarations, including evidence of prefix success. The corresponding total medians are 730.56 and 729.50 ms. Paired totals improve in only three of five comparisons at 10 events, one at 64 and three at 124. None clears the four-win criterion even before charging storage and handoff. Keep full replay. Reusing a successfully elaborated term can reduce the final check while still leaving the main cost of re-establishing its dependencies.

## Foreground and background

[The load test](interactive.py) sends full-document LSP traffic to one worker. Each burst edits 31 dense documents and then a short foreground reader. It asks for all 32 symbol lists, checks names and diagnostic versions and waits for every reply. It also issues a cancellation, replaces the foreground document 20 more times and checks every surviving document. The [control launcher](queue_control.py) disables promotion or compact encoding independently. FIFO still coalesces replaced work.

[The recording](interactive.jsonl) contains eight rotated rounds and six bursts per process. Startup runs through initialization with a prepared analyzer. The foreground timer starts just before the short edit. The whole burst starts before the first dense edit and ends after the last reply. Timings are median / p95, with eight startup and 48 burst observations per arm. Every process must answer all 259 requests once, including initialization and shutdown. A cancellation may race with normal completion.

Use the median of each round's six observations when counting faster rounds in the second table.

| Scheduler and frame | Startup ms | Foreground ms | Whole burst ms | Cancellations |
| --- | ---: | ---: | ---: | ---: |
| fair-compact | 384.38 / 407.48 | 8.90 / 12.38 | 375.27 / 470.47 | 8/8 |
| fifo-full | 391.45 / 449.16 | 459.21 / 518.53 | 464.80 / 527.33 | 8/8 |
| fair-full | 395.05 / 480.96 | 10.67 / 14.80 | 428.53 / 522.11 | 8/8 |
| fifo-compact | 386.67 / 437.98 | 371.00 / 449.70 | 376.46 / 454.41 | 8/8 |

| Change | Faster foreground rounds | Faster whole rounds |
| --- | ---: | ---: |
| fifo-full → fair-compact | 8/8 | 8/8 |
| fifo-full → fair-full | 8/8 | 5/8 |
| fifo-compact → fair-compact | 8/8 | 4/8 |
| fair-full → fair-compact | 8/8 | 7/8 |
| fifo-full → fifo-compact | 7/8 | 7/8 |

The dense worker reply shrank from 121,910 to 64,140 bytes.

The small worker reply shrank from 13,973 to 11,322 bytes.

The timing host was an Apple M2 Max running macOS 27.3 with Python 3.15.3 and Lean 4.36.0. Both changes together reduced the foreground median from 459.21 to 8.90 ms, and the whole burst from 464.80 to 375.27 ms. All 8,288 replies were accounted for. Compare promotion alone at fixed encoding. It helped the foreground in all eight pairs at either encoding. The total time with compact frames improved in only four pairs when promotion was added. The encoding itself reduced total time in seven pairs under each scheduler. We keep both changes for their distinct effects on this workload. The priority rule preserves a turn for older work. The results offer no hard deadline under arbitrary edits or load.

### How long can a pending key wait

Assume calls keep completing, pending keys keep their places across replacements, new keys join the end and the watched key stays pending. [The queue proof](Fair.lean) allows arbitrary later keys to be promoted, subject to a limit of four consecutive overtakes. If `p` keys are ahead and the current streak is `s`, the remaining allowance is `5p + (4 − s)`. Every service of another key consumes at least one unit. Appending, replacing or dropping an unrelated key cannot increase the allowance.

With 32 pending keys, at most 31 are ahead, giving 159 turns. With 33 pending, the queue must free space before appending. Its first service or removal leaves at most 32 keys. Therefore **at most 160 other jobs** can start before the watched key receives a turn, excluding an already active call. Clock time is unbounded. Superseded text can be discarded, and an endlessly changing document can keep losing its result.

[Kernel replay](Replay.lean) checks four roots over 1,587 declarations with `propext` and `Quot.sound`. [The Python tests](../../tests/test_scheduler.py) reach 160 preceding services in an isolated queue with 33 keys and continuous promotions. They also check all 414 partial foreground orders for one through five keys. These tests relate the model to the implementation on selected schedules. A proof covering Python execution, OS scheduling and the entire editor protocol remains open.

### Two open buffers

[Run the real clients](clients.py) with the [editor harness](../editor/README.md#how-the-clients-are-tested). A test gate holds the verification of A open until a repair preview in B returns. After A delivers its result, cancel another preview in B after its request was written but before the analyzer reply is consumed. Require the cancellation response before releasing that gate. A new preview must match the contents of the first under a new offer ID. A still shows its approval. Force a Unicode error and undo, a mismatched save, a refused check, a complete replacement and a reopen. Stop the server and audit A independently.

Both Neovim 0.13.0 on macOS arm64 and VS Code 1.150.0 on Ubuntu 24.04 arm64 passed. The receiver obtained the same packet digest from both. The [scheduler tests](../../tests/test_scheduler.py) and [stdio tests](../../tests/test_lsp.py) separately exercise promotion order, cancellation and worker failure. The injected delays make the order observable. Use the separate timed runs for latency.

## Independent goal bytes

[The Lean prototype](Raw.lean) reads the original bounded ASCII file for `entalith.observation/1`. It checks lexical constraints before JSON loses number spellings. The [pinned Lean parser](https://github.com/leanprover/lean4/blob/611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9/src/Lean/Data/Json/Parser.lean#L220-L235) checks duplicate object keys after unescaping. Schema, limits, matrix shapes and bit order are checked independently of the Python decoder. The two paths share target data types with the frontend.

[The comparison](decoder.py) checks 271 inputs including reordered or escaped data, duplicate keys, numeric forms, booleans, lengths, branch counts, malformed bytes and 256 versus 257 records. Both routes decoded the same 110 inputs and rejected the other 161. Every decoded value matched the complete target fields and canonical bytes used for the goal digest. This pilot gives no general parser-equivalence theorem. It excludes other goal formats. The shipping launcher still selects goals through [Python](../../tools/goals.py).

## Repeat the checks

Run from the Entalith root with the [installed toolchain](../../docs/AUDIT.md#prepare-once). Set `q` to [the reviewed Git input](../README.md#optional-qristal-studies), or omit `--qristal "$q"` for local controls. Omit `--linked` to skip the extra native driver comparison on the contract and sampling matrix. The table check reads the published recordings. `--replay` also rebuilds the baseline for all 15 questions and compares the recorded digests.

```sh
work=$(mktemp -d)
python3 -ISB tests/test_session.py
python3 -ISB tests/session_matrix.py --qristal "$q" --linked
python3 -ISB tests/test_scheduler.py
python3 -ISB experiments/session/check.py --record "$work/changes.json" --cost "$work/cost.jsonl"
python3 -ISB experiments/session/decoder.py
python3 -ISB experiments/session/flags.py "$work/flags" --check
python3 -ISB experiments/session/report.py --check --replay
```

Omit `--record` to compare [the changed submissions](changes.json) directly. The flag study prints its result for comparison with [flags.json](flags.json). Use the [client prerequisites](../editor/README.md#repeat-the-checks) before running the two client commands. The long review measurement includes many independent builds. It needs a local C toolchain for the native control. Use a machine with no competing benchmark jobs and leave OS caches in place.

```sh
bin/entalith-lsp prepare --prepared "$work/frontend"
python3 -ISB experiments/session/clients.py neovim "$work/nvim" --prepared "$work/frontend"
python3 -ISB experiments/session/clients.py vscode "$work/code" --prepared "$work/frontend"
python3 -ISB experiments/session/interactive.py "$work/interactive.jsonl" --prepared "$work/frontend"
python3 -ISB experiments/session/measure.py "$work/review.jsonl"
python3 -ISB experiments/session/report.py --folder "$work" --replay
```
