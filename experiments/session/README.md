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

Now inspect `changed.ent` and `changed.json`. One projection bit changes on both sides. In the first layout `b6900000` and `b6910001` now give `1010101` and `0010101`. The requested guarantee has become false. The session restores the compiler products and rejects the proof. The verifier identifies observation row zero of `codec0` as the first failed reconstruction. It creates no second packet. A separate audit of the prior packet refuses the different independent goal. The command below deliberately exits with code 1.

```sh
bin/entalith verify "$work/test/changed.ent" --expect "$work/test/changed.json"
```

A [separate program change](../status/README.md#review-an-in-place-rebuild) tests a Rust crate. The five-layout example here is a synthetic test of an existing interpretation under change. It demonstrates how to state and break a guarantee with ordinary inputs. It cannot establish the accuracy of a physical decoder or the cost of learning Entalith. The [caller studies](../callers/README.md) separately examine integration with an existing project.

## Successive reviews

[The protocol](PROTOCOL.md) fixes the primary workload. [The input generator](workload.py) makes 15 edits covering 12 distinct submissions, including a changed event with a new goal, an incomplete schedule, a retyped reader, a wrong exposure and a change of line endings. Ten requests issue packets. The sequence alternates forward and backward. The [timer](measure.py) rotates the five arms through all five positions and runs each in a separate Python process. No thresholds are imposed on CI machines.

- **clean** starts the ordinary CLI from source for each request.
- **session** sends one request at a time to `bin/entalith session --json`, including startup, building imports, installing the private trees, checking them and closing the process.
- **linked** builds a native [driver](native.py) with `leanc -O0` and the shared Lean runtime. It uses the same private store and launches a new copy of the executable for each request. This experimental Python harness calls the internal API. The linked control always uses the aggregate driver. The clean and session paths use the isolated driver for an observation. Its build includes C generation and linking. It adds trust in the linker, loader and local executable build. It provides no reusable distribution.
- **groups** knows the workload in advance and runs eight existing same-goal CLI batches. Answers are checked in each batch's request order and matched back to the original labels.
- **mixed** knows all questions in advance and submits them to the internal source-based driver in a single build. The last two controls compare reports only. Neither issues packets. Neither measures feedback while editing. The internal mixed batch uses the aggregate driver for all profiles.

[The recording](review.jsonl) includes the protocol hash, input identities, baseline report and packet digests, completion order, cumulative microseconds at each reply or batch and total time through shutdown. Each timed run loads the same comparison bytes before the clock starts. The timer includes input acquisition, checking, comparison and any issuance. It excludes installation, fixture materialization, baseline creation, parent harness startup and final disposal of the outer test directory. A batch reply cannot supply an earlier edit on demand.

Time pairs give median / nearest-rank p95. The first-reply comparison uses the difference within each round, with positive values indicating extra delay. The largest delay is zero if every first reply is at least as fast as clean replay. Total and first result each have five observations per arm, so p95 in those columns is the maximum. Later results pool 70 consecutive differences per sequential arm. Peak memory is the maximum observed `ru_maxrss` for the timing process and separately for its waited-for children, in MiB. Neither value measures a simultaneous whole process tree. A win means a strictly lower paired total for the first named arm. Speedup is the median of the five within-round ratios. Break-even is the first result after which every remaining cumulative time, including that result, is strictly lower.

| Arm | Total s | First result s | Later results s | Peak parent / children MiB |
| --- | ---: | ---: | ---: | ---: |
| clean | 183.14 / 191.83 | 12.56 / 13.20 | 12.33 / 13.44 | 31.2 / 1234.3 |
| session | 33.44 / 34.61 | 12.44 / 12.78 | 1.62 / 2.03 | 31.2 / 1231.4 |
| linked | 29.82 / 30.75 | 17.21 / 17.84 | 1.01 / 1.27 | 63.4 / 856.4 |
| groups | 97.86 / 101.85 | batch | batch | 34.2 / 1228.6 |
| mixed | 18.69 / 19.01 | batch | batch | 38.3 / 1236.0 |

| Pair | Wins | Paired median speedup | Break-even by round |
| --- | ---: | ---: | --- |
| session vs clean | 5/5 | 5.42× | 1, 2, 2, 2, 1 |
| linked vs clean | 5/5 | 6.10× | 2, 2, 2, 2, 2 |
| linked vs session | 5/5 | 1.13× | 10, 10, 9, 10, 9 |
| mixed vs groups | 5/5 | 5.26× | batch |

| First reply vs clean | Slower starts | Median difference s | Largest delay s |
| --- | ---: | ---: | ---: |
| session | 3/5 | +0.09 | 0.20 |
| linked | 5/5 | +4.76 | 5.27 |

- Each session compiled 63 imports and restored 786 out of 849 required across the 15 requests.
- Session build in a separate run took 11.15 / 11.60 s.
- Native build and link took 15.81 / 16.42 s.
- Independent audit of reader took 12.55 / 13.64 s.
- Independent audit of early took 12.73 / 13.41 s.

**Use a session for successive edits.** Across five pairs on an Apple M2 Max with macOS 27.3, Python 3.15.3 and Lean 4.36.0, the median total fell from 183.14 to 33.44 seconds. The median paired speedup was 5.42×. Cumulative time stayed lower from the first reply in two pairs and from the second reply in the other three. The session starting with the reader built 61 imports. The reverse sequence started with 57 for the early stop and added four for the reader. In both orders parity needed two additional modules for the observation driver and reused 29. There were 15 fresh Lean invocations and no skipped proof checks. A recipient's clean audit still paid for a build.

**Keep the ordinary CLI for one submission.** The first session reply varied from 1.23 seconds earlier to 0.20 seconds later. Both paths built all the imports they needed for that reply. The difference cannot be attributed to reuse. The native control had the lowest total of the three sequential paths. It first achieved a lasting cumulative advantage over the session on reply nine or ten, depending on the round. Its first reply was slower than clean replay in all five pairs. The 1.13× median paired advantage over the session across the full sequence includes building locally but omits the cost of distributing, maintaining and authenticating another executable. Keep it as a control while measuring longer projects.

**Separate batches from editing.** The mixed internal batch had all 15 questions up front. At a median of 18.69 seconds, it returned reports and issued no packets. Today's CLI can check a group of files with one expectation and one image. Use the session if later questions depend on earlier replies or the reviewer needs packets. See the [project study](../projects/README.md#time-the-edit-sequence) for batches of related proofs that include issuance.

All five rounds are included. The host retained OS caches and normal desktop activity. The timings describe this workload on this host. They give no general latency bound.

**Isolation and agreement.** All timed answers are compared to complete canonical reports for the same review. Check the actual packet bytes and digest on issue. For audit, first require `AUDITED`, audit mode and the issued digest, then compare with the verification report. [The larger differential study](../../tests/session_matrix.py) compares source-built batches of up to 12 with one fresh verifier process per session request. Each reference family uses a single workspace. The full suite includes pinned upstream objects. With `--reverse`, the reference batches stay fixed and each family of session and native requests runs in the opposite order. After all four comparisons, the test changes one byte in a private copy of an imported Lean source, preserving file size and modification time. The reviewer must detect the change before restoring the old product and retire the store.

| Family | Reports compared | Approved contract packets compared |
| --- | ---: | ---: |
| Registered plans | 87 | — |
| Plans with a test-only review | 15 | — |
| Authored contracts | 144 | 28 |
| Sampling | 90 | 18 |

All 336 reports and 46 eligible packets matched. We repeated each family in reverse session order on macOS with the original reference order. All comparisons still matched. Both runs cover the same cases. The [integrity tests](../../tests/test_session.py) also cover changed products, paths, modes, missing files, a replaced manifest, review and toolchain drift, framing errors and a clean recipient. The native control also runs the 144 contract and 90 sampling requests against those references. It uses the same kernel. It cannot catch errors shared by both drivers.

[The earlier transfer check](../../docs/VALIDATION-080.md#session-controls) moved packets between macOS and a network-isolated Ubuntu container. For the current review, use the [offline exchange](../distribution/README.md#cross-platform-rehearsal). For one local reproduction, [the CLI test](../../tests/test_session.py) gives the recipient a new directory with the lock and its listed sources. It supplies the expected reader separately and compares the complete audit response with the verification response after accounting for mode and status. These results cover the tested controls. Keep the [host assumptions](../../SECURITY.md#review-sessions) in force.

## What can cross a pause

Insert a second `resume`. The interactive controller ignores a refused action, so the final state can be unchanged. The strict history fails at event nine. Even an observer of the **entire** final state can miss this difference.

[The cut laws](Cuts.lean) quantify over every list of events and every split, including the endpoints. Strict success is equivalent to success on both sides through some intermediate state. A refusal comes from the prefix or a successful prefix followed by that refusal in the suffix. The first refusal has a preceding successful history. If a refused step can be inserted between two successful pieces, no predicate on the final interactive state recognizes exactly the strictly successful histories. A concrete duplicate resume instantiates this obstruction.

A `Prefix` is indexed by the image, scene, complete schedule and reached state. It supplies the image link and strict success. Given a successful suffix under the same screen, epoch and budget, a settled lease and the inferred answer, `finish` gives the requested contract. [Fresh replay](Replay.lean) checks eleven roots with 3,096 reachable declarations and only `propext` and `Quot.sound`. It checks the derived type against a separately selected goal. Reusing the old proof at nine other types must give the kernel's declaration type mismatch. Two of those other types have valid new proofs.

[Thirteen actual submissions](changes.json) exercise a different boundary. All have distinct input identities. All twelve edits refuse the original packet. Increasing credits, changing the screening policy or widening the band to 19–21 or 20–22 still permits fresh evidence. Changing epoch, order, image, a pause or a second resume, and reducing credits each cause a refusal. At 20–24 a rival becomes feasible. The old narrowing is rejected, and a new conflict claim succeeds. These are separate controls for type identity, packet identity and semantic validity.

### Cost of checking a continuation

[Generate](check.py) five suffix variants for each history length. Change the owner consistently in the last reservation and submission. Longer histories pad the common part with pause and resume events. For each length, compare a fresh full proof with a proof using an already elaborated prefix theorem. [The timer](Cost.lean) checks equality of the root types, collects dependencies, replays them in a fresh kernel and checks the term. The continuation must include the saved theorem in its closure. The full term must omit it.

[The 45 samples](cost.jsonl) report median / p95 for five observations per row. Here p95 is the maximum. `save` is a separate measurement of checking the prefix alone. It is already a dependency of `part`, so adding the two times would double count. The timers begin with available proof terms. They exclude parsing, term elaboration, compilation, transport and disk storage. A lower root check measures saved reduction work only.

| Events | Proof | Declarations | Collect ms | Replay ms | Root ms | Total ms |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | full | 3057 | 50.64 / 51.50 | 654.85 / 657.77 | 5.10 / 5.60 | 711.40 / 714.34 |
| 10 | part | 3069 | 50.89 / 51.60 | 657.50 / 660.95 | 2.54 / 3.13 | 710.95 / 714.97 |
| 10 | save | 2702 | 41.66 / 42.54 | 499.91 / 502.95 | 3.28 / 4.07 | 545.73 / 549.25 |
| 64 | full | 3057 | 50.55 / 52.58 | 649.57 / 653.13 | 12.47 / 13.64 | 712.53 / 715.43 |
| 64 | part | 3069 | 51.28 / 52.51 | 668.99 / 671.13 | 2.67 / 3.07 | 722.33 / 725.48 |
| 64 | save | 2702 | 41.68 / 42.11 | 496.99 / 503.68 | 10.16 / 10.85 | 549.55 / 555.52 |
| 124 | full | 3057 | 50.25 / 51.29 | 649.53 / 653.29 | 21.53 / 22.50 | 720.77 / 725.89 |
| 124 | part | 3069 | 50.13 / 50.56 | 665.97 / 668.75 | 3.02 / 3.29 | 718.76 / 721.95 |
| 124 | save | 2702 | 41.24 / 41.42 | 497.52 / 500.17 | 17.43 / 18.00 | 555.99 / 557.97 |

At 124 events the median final term check fell from 21.53 ms to 3.02 ms. The continuation added 12 declarations, including evidence of prefix success. Median totals were 720.77 ms for a full proof and 718.76 ms for a continuation. Pair each continuation with its own full proof before taking the median difference. At 124 events the continuation cost **1.10 ms more** on that comparison and won two of five pairs. At 10 events it saved 0.47 ms and won three pairs. At 64 events it cost 7.93 ms more and lost all five pairs. At all three lengths, the last term check alone was faster in every pair.

As in the [0.6 trials](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/session/README.md#cost-of-checking-a-continuation), no history length showed a saving in four of five pairs. The result varies with the run and history length. This control also excludes transport and storage. Keep full replay until a checkpoint shows repeatable savings with those costs included.

## Foreground and background

[The load test](interactive.py) sends full-document LSP traffic to one worker. Each burst edits 31 dense documents and then a short foreground reader. It asks for all 32 symbol lists, checks names and diagnostic versions and waits for every reply. It also issues a cancellation, replaces the foreground document 20 more times and checks every surviving document. The [control launcher](queue_control.py) disables promotion or compact encoding independently. FIFO still coalesces replaced work.

[The recording](interactive.jsonl) contains eight rotated rounds and six bursts per process. Startup runs through initialization with a prepared analyzer. The foreground timer starts just before the short edit. The whole burst starts before the first dense edit and ends after the last reply. Timings are median / p95, with eight startup and 48 burst observations per arm. The startup p95 is the maximum. Every process must answer all 259 requests once, including initialization and shutdown. A cancellation may race with normal completion.

Use the median of each round's six observations when counting faster rounds in the second table.

| Scheduler and frame | Startup ms | Foreground ms | Whole burst ms | Cancellations |
| --- | ---: | ---: | ---: | ---: |
| fair-compact | 396.07 / 401.75 | 9.03 / 9.69 | 373.72 / 478.49 | 8/8 |
| fifo-full | 403.15 / 461.06 | 418.36 / 444.09 | 423.07 / 448.82 | 8/8 |
| fair-full | 410.14 / 430.88 | 10.66 / 11.34 | 424.39 / 450.74 | 8/8 |
| fifo-compact | 401.14 / 473.84 | 373.43 / 385.98 | 378.24 / 395.43 | 8/8 |

| Change | Faster foreground rounds | Faster whole rounds |
| --- | ---: | ---: |
| fifo-full → fair-compact | 8/8 | 7/8 |
| fifo-full → fair-full | 8/8 | 4/8 |
| fifo-compact → fair-compact | 8/8 | 5/8 |
| fair-full → fair-compact | 8/8 | 8/8 |
| fifo-full → fifo-compact | 8/8 | 8/8 |

The dense worker reply shrank from 122,194 to 64,424 bytes.

The small worker reply shrank from 14,204 to 11,553 bytes.

On one Apple M2 Max running macOS 27.3, Python 3.15.3 and Lean 4.36.0, moving from FIFO with full frames to promotion with compact frames reduced median foreground time from 418.36 to 9.03 ms. Median whole-burst time fell from 423.07 to 373.72 ms. Its p95 rose from 448.82 to 478.49 ms. The active document benefited most. All 8,288 replies were accounted for. At either frame size, promotion helped the foreground in all eight pairs. It shortened the entire burst in four pairs with full frames and five with compact frames. Compact encoding reduced whole-burst time in all eight pairs under both policies. Promotion lets the foreground start sooner while preserving a turn for older work. These observations give no hard deadline under other edit patterns or loads.

### How long can a pending key wait

Assume calls keep completing, pending keys keep their places across replacements, new keys join the end and the watched key stays pending. [The queue proof](Fair.lean) allows arbitrary later keys to be promoted, subject to a limit of four consecutive overtakes. If `p` keys are ahead and the current streak is `s`, the remaining allowance is `5p + (4 − s)`. Every service of another key consumes at least one unit. Appending, replacing or dropping an unrelated key cannot increase the allowance.

With 32 pending keys, at most 31 are ahead, giving 159 turns. With 33 pending, the queue must free space before appending. Its first service or removal leaves at most 32 keys. Therefore **at most 160 other jobs** can start before the watched key receives a turn, excluding an already active call. Clock time is unbounded. Superseded text can be discarded, and an endlessly changing document can keep losing its result.

[Kernel replay](Replay.lean) checks four roots over 1,587 declarations with `propext` and `Quot.sound`. [The Python tests](../../tests/test_scheduler.py) reach 160 preceding services in an isolated queue with 33 keys and continuous promotions. They also check all 414 partial foreground orders for one through five keys.

[Record the Python queue](observe.py) after each submission, withdrawal and dispatch. [Lean](Observe.lean) reconstructs the streak from zero and checks every observed pending list against a `Move`. For each initial key it constructs a `Wait` up to the actual dispatch, applies `bounded` and returns the service count. The recorder compares that count with the observed position. The test includes all 2,371 partial foreground orders for one through six keys and a continuous-arrival case with replacements and a withdrawal. All 13,725 initial keys matched. Four negative controls failed as intended, including a real queue run with a fifth consecutive promotion, an altered list, a withdrawn initial key resubmitted under the same name and a missing final dispatch.

The model allows any eligible promotion. It does not specify the choice among waiting foreground requests. The Python ordering tests check that separately. This connects the theorem to the recorded histories. A proof covering arbitrary Python execution, OS scheduling and the entire editor protocol remains open.

### Two open buffers

[Run the real clients](clients.py) with the [editor harness](../editor/README.md#how-the-clients-are-tested). A test gate holds the verification of A open until a repair preview in B returns. After A delivers its result, cancel another preview in B after its request was written but before the analyzer reply is consumed. Require the cancellation response before releasing that gate. A new preview must match the contents of the first under a new offer ID. A still shows its approval. Force a Unicode error and undo, a mismatched save, a refused check, a complete replacement and a reopen. Stop the server and audit A independently.

Neovim 0.13.0 and VS Code 1.150.0 both passed on macOS 27.3 arm64. The receiver obtained the same packet digest from both. The [scheduler tests](../../tests/test_scheduler.py) and [stdio tests](../../tests/test_lsp.py) separately exercise promotion order, cancellation and worker failure. The injected delays make the order observable. Use the separate timed runs for latency.

## Independent goal bytes

[The observation decoder](../../language/ObservationGoal.lean) reads the original bounded ASCII file for `entalith.observation/1`. It checks lexical constraints before JSON loses number spellings. The [pinned Lean parser](https://github.com/leanprover/lean4/blob/611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9/src/Lean/Data/Json/Parser.lean#L220-L235) checks duplicate object keys after unescaping. Schema, limits, matrix shapes and bit order are checked independently of the Python decoder. The two paths share target data types with the frontend.

[The comparison](decoder.py) checks 271 inputs including reordered or escaped data, duplicate keys, numeric forms, booleans, lengths, branch counts, malformed bytes and 256 versus 257 records. Both routes decoded the same 110 inputs and rejected the other 161. Every decoded value matched the complete target fields and canonical bytes used for the goal digest.

An exhaustive edit test starts with the 185-byte canonical form of [parity.json](../../goals/parity.json). Each implementation replaces each byte independently with all 255 other byte values. The two decoders agreed on all **47,175 substitutions**, including 47,127 refusals. Among 48 accepted edits, 13 flip a bit, nine change the epoch and 26 change the branch identifier. They produce 41 distinct canonical goals. For instance, changing `20` to `-0` or replacing its first digit with a JSON space gives the same identifier. Each accepted edit must match in target fields, canonical bytes and digest. This checks decoding. A syntactically valid goal still needs its own evidence.

[The test driver](Raw.lean) uses the same decoder as the observation and project commands. The shipping launcher selects the goal in [Python](../../tools/goals.py), gives the independent bytes to Lean and checks the canonical result. [Separate reference terms and profile comparisons](../projects/README.md#measure-the-entry-points) check another boundary. The study excludes the other goal formats and gives no general parser-equivalence theorem.

## Repeat the checks

Run from the Entalith root with the [installed toolchain](../../docs/AUDIT.md#prepare-once). Set `q` to [the reviewed Git input](../README.md#optional-qristal-studies), or omit `--qristal "$q"` for local controls. Omit `--linked` to skip the extra native driver comparison on the contract and sampling matrix. The table check reads the published recordings. `--replay` also rebuilds the baseline for all 15 questions and compares the recorded digests.

```sh
work=$(mktemp -d)
python3 -ISB tests/test_session.py
python3 -ISB tests/session_matrix.py --qristal "$q" --linked
python3 -ISB tests/session_matrix.py --qristal "$q" --linked --reverse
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
