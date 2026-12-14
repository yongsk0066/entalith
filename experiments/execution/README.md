# Execution studies

Run from the repository root after [installing Lean](../../docs/AUDIT.md#prepare-once). Use Python 3.11 or later. Of the three commands below, only the last needs Node.js. The stored observations used Apple Silicon, Python 3.15.3, Lean 4.36.0 and Node 26.15.0. Neither Rust nor a separate Qristal checkout is required here. [Rebuilding the Rust probes](../README.md#optional-qristal-studies) tests a separate link.

```sh
python3 -I experiments/execution/replay.py --check
python3 -I experiments/execution/join.py --check
python3 -I experiments/execution/decoder.py --check
```

## Assemble your own file

[Two short functions](assembled.py) start from WebAssembly text. Both take an address and a value. A load at `address + 1` traps if the address is the last byte of memory. What is left at the address?

| Program | Operation order | At the trap on `65535, 259` |
| --- | --- | --- |
| [nextByte](nextByte.ent), 67 bytes | Store the low byte, then load | The store completed. The byte is 3 |
| [peek](peek.ent), 93 bytes | Load, then store only if the second argument is nonzero | The load trapped before the store. The byte is 0 |

Use Binaryen 134 with `wasm-as` on the search path for this optional exercise. [The script](assembled.py) writes the text and checks the assembler output against the measured bytes. The verifier only receives the binary, contract and independent [nextByte](nextByte.json) or [peek](peek.json) goal.

```sh
work=$(mktemp -d)
python3 -I experiments/execution/assembled.py "$work/modules"
for name in nextByte peek
do
  casefile="experiments/execution/$name"
  bin/entalith verify "$casefile.ent" --expect "$casefile.json" \
    --artifact "$work/modules/$name.wasm" --bundle "$work/$name.vproof"
  bin/entalith audit "$work/$name.vproof" --source "$casefile.ent" --expect "$casefile.json"
done
```

Both traces verify. Change the fourth event in **both** the source and goal to the other program's byte. The [regression test](../../tests/test_language.py) requires rejection at line 9 for each false claim. You can also start from [a standalone Rust crate](../status/README.md) and change its implementation.

## Editing a trace

**Proved.** A [checkpoint](../../library/wasm/Resume.lean) contains a decoded code body, initial and current memories, and proofs of successful loading and execution of the prefix. `recheck_iff` holds for any proposed checkpoint and suffix. The same build label, export, complete marked image and prefix followed by this suffix must match the request. The ABI is fixed by the interpretation. Reuse then gives the same verdict as a full check of both profile eligibility and the [trace contract](../../library/wasm/Trace.lean). Otherwise the evaluator starts over.

**Measured.** The [driver](replay.py) sends [14 proposals](edits.json) to the [Lean evaluator](Resume.lean). Separately it verifies the original and changed submissions with staged modules and repeats the changed batch in a second empty directory. It compares entire reports, including dependencies and policy, and the bytes of each approved bundle. It also tries the original packet with the newly selected goal, source and image.

| Proposed reuse | Evaluator action | Verification |
| --- | --- | --- |
| Two unchanged controls | Resume after 9 and 7 events | Both accepted. Only these two original packets still match |
| New build label in both inputs | Restart despite unchanged bytes | Accepted under the new identity |
| Source-only build or ABI edit | Stop at input comparison | Both rejected |
| Data byte 42 → 43, then change the requested result too | Restart on each file change from the baseline | Old result rejected, new result accepted |
| Replace `store8` with an unsupported instruction | Restart | Rejected before the first invocation |
| Claim the pre-trap store rolled back | Prefix of 3 is reusable. Prefix of 4 is stale | Both rejected |
| Write zero into the table, retaining the old expectation | Prefix of 7 is reusable. Prefix of 8 is stale | Both rejected at the next call |
| Specify the actual return, cell and neighbor after corruption | Try the same two prefixes | Both accepted for the altered finite trace |

There were five resumes, seven restarts and two input rejections. All decisions agreed. All twelve changed proposals failed to bind the old packet. The [attempt counter](../../library/wasm/Resume.lean) counts transitions up to and including the first failing event. The five matches took 11 transitions versus 44 from the start. The seven restarts took 43 in either mode. The two input failures took zero. `Checkpoint.saved` proves why the difference of 33 equals the combined length of the matched prefixes, even for failing suffixes. Unchanged controls account for 16 of the 33. These counts exclude creating a checkpoint, comparing inputs, decoding, compilation and kernel replay. The experiment also runs the full reference check. It provides no wall-clock speedup estimate.

This study uses an in-memory state carrying its own reachability evidence. The public CLI always reconstructs the proof from scratch. Persistent cross-version proof reuse, changes of semantic definitions and policy migration remain [1.0 work](../../docs/ROADMAP.md).

## Branch joins

**Proved.** [Exact forward collection](../../library/Join.lean) and splitting the continuation recursively agree for any state space, sequence of two-way steps and postcondition. The reconstruction rule takes one hypothesis covering all reachable final states. The [integer fixture](Branch.lean) adds or subtracts each successive index starting at one. It increments an epoch and writes the choice into memory. A postcondition may inspect all of this state. The exact summary can retain exponentially many distinct states. Its compact proof representation does not guarantee a fast solution for the remaining hypothesis.

**Applied to Wasm.** [`joined_iff`](../../library/wasm/Branch.lean) uses this same rule for pairs of alternative events and full Wasm memories. An expected trap keeps the memory at the fault. An incorrect observation stays in the reachable set as a failure. It makes the final obligation false. In [the accumulator proof](../../tests/Invocation.lean), choose either `128, 2` or `2, 128`, then write to one of two neighbors of the cell. One continuation proves the return 28 at `1, 1` and the exact updated memory for all four paths. One wrong observation or a write to the cell itself defeats that conclusion. These are Lean library proofs. The public trace syntax describes a single path.

**Measured on the integer fixture.** We used the same branch depths as the [Why3 generation study](../../docs/COMPARISON.md#measured-generation-cost). [Two proof terms](Bench.lean) are checked against exactly the same `Branch.Goal` with the same input, arbitrary final predicate and one universally quantified hypothesis. Direct expansion constructs each path and applies that hypothesis at every leaf. The joined version instantiates a preproved general theorem and passes the hypothesis once. The counts below are direct / joined.

| Steps | Hypothesis uses | Printed proof bytes | Tree nodes | Distinct subterms | Replay and root, ms |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 / 1 | 335 / 167 | 83 / 37 | 53 / 25 | 5.677 / 6.973 |
| 2 | 4 / 1 | 1,164 / 211 | 295 / 49 | 92 / 28 | 5.853 / 6.797 |
| 4 | 16 / 1 | 11,018 / 299 | 2,727 / 73 | 256 / 34 | 6.796 / 6.789 |
| 8 | 256 / 1 | 516,426 / 475 | 124,423 / 121 | 2,960 / 46 | 43.846 / 6.890 |
| 10 | 1,024 / 1 | 3,012,170 / 565 | 720,903 / 145 | 11,440 / 52 | 194.784 / 7.518 |

The proof sizes are UTF-8 bytes from Lean's expression rendering, `Expr.sizeWithoutSharing` and a structural set of expression nodes. Each [time](join.json) is the median of seven trials alternating the order of the two routes. Each trial includes replay of the actual declarations in an empty kernel (148 direct, 168 joined) and checking the root. It excludes building the harness, generating the expression, finding dependencies and printing. The larger fixed cost of the shared proof matters for small inputs. Times are host-specific. No comparison to another system's execution speed follows.

**Precision control.** Starting at zero, [enumerate](join.py) every sign sequence. For each integer between the extremes, ask if the final value must differ from it. Direct and exact collection agree for all 3, 7, 21, 73 and 111 queries at the five depths. Replacing the reachable values by their enclosing interval loses 1, 3, 10, 36 and 55 true exclusions respectively. Lean separately checks that zero is impossible at depth two but survives the interval. These queries observe only the integer. The equivalence theorem allows arbitrary predicates.

Run `join.py` without `--check` for new timings. The check mode replays both routes once at every depth, compares structural counts and recomputes the published medians from the samples. No timing threshold controls proof acceptance.

## Binary comparison

**Measured.** The [generator](decoder.py) uses the two Qristal images, `neighbor` and the two assembler outputs. For each it includes the original and every one-bit edit. The final series exercises every possible terminating fifth LEB32 byte for both signed constants and unsigned offsets, shorter redundant encodings, invalid stacks and branch boundaries. It also tests all 16 combinations of optional table, extra local, block and data section. The 17 new rejection controls cover undeclared local references, invalid control structure for the fragment, truncated sections and trailing bytes. The [Lean probe](Probe.lean) uses the actual decoder and machine. The [host probe](engine.mjs) requires engine validation for every accepted decode, then compares instantiation and execution. The table records [Node.js](https://nodejs.org/en/learn/getting-started/introduction-to-nodejs) 26.15.0 with V8.

| Series | Files | Both reject | Engine accepts outside fragment | Instantiation fails | Run | Returns | Traps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Product | 7,225 | 754 | 146 | 13 | 6,312 | 31,370 | 190 |
| Accumulator | 7,497 | 884 | 184 | 13 | 6,416 | 31,730 | 350 |
| Neighbor | 705 | 528 | 135 | 2 | 40 | 129 | 71 |
| nextByte | 537 | 400 | 112 | 0 | 25 | 80 | 45 |
| peek | 745 | 592 | 108 | 2 | 43 | 138 | 77 |
| Boundaries | 307 | 245 | 2 | 0 | 60 | 224 | 76 |
| Total | 17,016 | 3,403 | 687 | 30 | 12,896 | 63,671 | 809 |

For each runnable image we used `(0,12)`, `(128,2)`, `(1,1)`, `(0xffffffff,0xfffffffe)` and `(65535,259)` in sequence on the same instance. We compared memory size, nine byte probes initially and after every call, and the return or trap at every call. Out-of-range probe addresses are identified separately. All 64,480 observations of invocation outcomes agreed. `--check` requires unchanged [counts](decoder.json) of files, instantiation failures, runnable images, returns and traps in each series. It checks each optional-section control and the SHA-256 digests of the ordered corpus and the Lean predictions. A different set of accepted binaries with the same counts would change the prediction digest. Engine support for additional features can change the classification of files outside the fragment.

**Second engine.** Repeat with [Bun](https://bun.com/docs/runtime), which uses JavaScriptCore. With Bun 1.4.3, [all supported outcomes](decoder-bun.json) agreed, including the same 30 failures to instantiate. Bun validated 699 files outside the fragment, while Node validated 687. Neither count implies set inclusion. Only the constructed corpus runs in either engine.

```sh
python3 -I experiments/execution/decoder.py --engine bun --check
```

Run the comparison on trusted test inputs only. The [public verifier](../../docs/TARGET.md) checks data inside the model. Agreement on these samples supplies evidence about the chosen semantics. It cannot establish equivalence with every WebAssembly engine, unseen memory cells or the complete standard.
