# Evidence from the first experiments

2026-12-14 · Initial snapshot · Compiled probes extended 2026-12-15 · [Reproduction instructions](../experiments/README.md)

Can a checked theorem about a model, a successful run of a compiled checker and a correct answer for this input be distinguished in practice? We studied all three boundaries. The mathematical bridge checked in Lean. The initial executable evidence consisted of finite comparisons. The [subsequent product contract](TARGET.md) checks the exact image in a restricted model. The question about a particular camera image remains open.

The [architecture comparison](COMPARISON.md) reports the separate Why3 and Loom studies. The [validation record](VALIDATION.md) covers current kernel replay and plan mutations. All external inputs on this page come from [Qristal 0.5.0 at 32a1f7a](https://github.com/yongsk0066/qristal/tree/32a1f7aeb52f8fdc4203a1220038c009104d770a). The experiments ran on Apple Silicon with Lean 4.36.0, Python 3.15.3, Rust 1.100.0, Node 26.15.0 and OpenJDK 27.0.1.1. LLVM 22.1.8 provided the disassembler. The Rust compiler reports LLVM 23.1.5. There are no latency or comparative prover performance claims here.

For later results see the [repeated handoffs](../experiments/handoff/RESULTS.md) and [independent builds](../experiments/handoff/BUILDERS.md). Those studies have their own inputs and measurements.

## A fixed graph in Lean

**Proved.** The [bridge study](../experiments/lean/Bridge.lean) imports the upstream GraphFace and Recovery files as separate modules. It uses their actual definitions. We checked seven named conclusions and inspected their transitive axiom lists.

| Conclusion | Scope | Axioms reported |
| --- | --- | --- |
| `transport` | A related abstract witness for each permitted concrete input, plus preservation of its guarantee, suffices | None |
| `zero_net_balanced` | On a completely enumerated vertex type without duplicate vertices, zero net flow at every vertex implies Qristal's balance predicate | propext, Quot.sound |
| `shifted_minimum` | With the same enumeration and feasible edges, zero net flow implies no integer shift lowers the cost | propext, Quot.sound |
| `inhabited_payload` | A cover, successful agreement on its outer sets and a feasible witness give both existence and payload agreement | None |
| `no_widening` | A fact restricted to naturals at most three cannot be widened to all naturals | propext, Quot.sound |
| `empty_agreement` | Universal agreement can hold with no possible code | None |
| `unbalanced_edge` | A tight single edge can admit an improvement if balance is omitted | propext |

The key step writes any integer vertex function as a sum of weighted indicator functions. The flow pairing is linear in that function. Zero pairing with every indicator therefore gives zero pairing with every function. The final implication uses the upstream `optimal` theorem. This argument permits parallel edges and self-loops. It uses mathematical integers. Translating an actual Rust accumulation into this pairing is still open.

**Control.** Replacing the explicit integer rewrites and `omega` in `split_sum` with `grind only` produced a type-correct proof with an additional `Classical.choice` dependency in both downstream graph conclusions. The audit rejected it. This is an observation about this proof and toolchain. This earlier experiment reads the diagnostics for named outputs of reviewed code. The [plan audit](../audit/Kernel.lean) instead traverses Lean declarations and rechecks reconstructed terms in the kernel. Both rely on the installed toolchain.

## Compiled probes

**Measured.** Two builds in separate output directories produced identical modules after path remapping. All three exported memory, started with 17 pages and had no imports. The counts cover all defined functions. Reachability of every graph instruction was not established.

| Module | Bytes | Functions | SHA-256 |
| --- | ---: | ---: | --- |
| product | 903 | 1 | `c33aacc10c185aa4d94d5c7e25ac2b0952cbfb971e262099b5bac814bcf9911a` |
| accumulate | 937 | 1 | `6c5670f0602d2eaabf69b27dec5661472e1a034b0aa5f72cf86dd30efe4e16de` |
| triangle | 19,617 | 66 | `6bd7a02cf3406429097c717cad7c97a1bcf56958b7528cc35f02176f00541837` |

These are [small exports](../experiments/wasm/probe.rs) calling real functions. The distributed Web SDK has a different build and caller. Without path remapping, two earlier 19,673-byte triangle builds differed at a single byte in a source path. The observed behavior agreed. Reproducing a digest identifies a file. It gives no result about its semantics.

### Field multiplication

The product export masks both i32 arguments to eight bits. Either zero operand exits the block early. Otherwise two unsigned byte loads at base 1,049,088 index a third at base 1,048,576. The active data segment has 768 bytes. Two byte values sum to at most 510, within the 512-byte exponent table. The disassembly contains `block`, `br_if`, `local.tee` and `i32.load8_u`. There is no function call or store in this body.

[The reference](../experiments/wasm/check.mjs) multiplies polynomials without carries and performs long division. Each row tests all 65,536 ordered byte pairs in one Node instance, with the same module bytes.

| Comparison | Mismatches |
| --- | ---: |
| Initial memory, modulus 0x11D | 0 |
| Initial memory, deliberately different modulus 0x11B | 63,232 |
| Correct modulus, host flips the low bit of the first exponent byte | 1 |
| Host restores that byte, correct modulus | 0 |

The changed answer was `product(1,1) = 0`. The host changed the memory after instantiation. A digest of the module would still match. An additional call outside the byte sweep, `product(256,1)`, returned zero through truncation. The [subsequent contract](TARGET.md#which-changes-matter) covers all i32 inputs, their low-byte projection and prefix-preserving memory growth. Each invocation requires an intact table. An exhaustive VM comparison leaves the decoder, execution semantics, implementation of the VM and reference relation unproved.

### Stateful accumulation

**Measured.** The second arithmetic wrapper reads and writes the byte at 1,049,344. On the unshared wasm32 build, Rust's relaxed byte operations became ordinary loads and stores. The [host comparison](../experiments/wasm/check.mjs) reset that byte for every pair of inputs and every possible initial byte. All 16,777,216 triples agreed on both the returned value and the stored byte with the independent polynomial calculation followed by XOR.

A further 65,536 successive calls kept nonzero high bits in the arguments and used the previous result as the next seed. The run included a one-page growth and a write of 77 to the adjacent byte. The final cell was zero and the adjacent byte remained 77. After `accumulate(128, 2)` returned 29, corrupting the first exponent byte changed the next `accumulate(1, 1)` from 28 to 29. Restoring the table allowed the following call to return 28.

**Proved.** The [two-call contracts](TARGET.md#two-calls) cover arbitrary i32 inputs and the entire modeled memory under explicit preconditions. The [corruption counterexample](../tests/Invocation.lean) rules out a particular host change. A caller still needs to establish the table and connect its own inputs to this specific wrapper.

### Two views of the lookup

**Measured.** We emitted optimized textual MIR for the actual dependency and disassembled all three Wasm probes. A second build in a different directory matched the [pinned inventory](../experiments/wasm/inspection.json). The [inspection script](../experiments/wasm/inspect.mjs) checks the compiler revision, harness lock, MIR function and allocation, binaries and normalized instruction streams. It records both field wrappers' full instruction lists and all three opcode counts.

| View | Observation | Missing link |
| --- | --- | --- |
| Rust MIR of `gf_mul` | Two u8 arguments, eight blocks, two zero switches, two indices into 256 bytes and a sum into 512 bytes, each access guarded by a bounds assertion | No export ABI, memory addresses, host writes or proof of translation |
| Product Wasm | 25 instruction lines including the two ends, two masks, two conditional branches and three unsigned byte loads | The proof supplies byte interpretation, bounds, invocation and table identity under the stated precondition |
| Accumulator Wasm | 36 lines including the two ends, four unsigned byte loads, one XOR and one byte store | Relate the cell to an intended production data structure and host protocol |
| Triangle Wasm | 7,955 instruction lines across 66 functions, 120 direct and 22 indirect call sites, one memory growth instruction | A module-wide inventory gives no proof of reachability or runtime call counts |

The MIR allocation and the 768 initial Wasm bytes starting at 1,048,576 matched byte for byte. Their SHA-256 is `3a88fa7dbaaebe5689457daf12c72900842d08a85e8dbf4d576972bc8c4c581e`. A JavaScript transcription using those MIR bytes agreed with the export on all 65,536 byte pairs. The comparison used the printed allocation only. Flipping the first byte of a temporary MIR copy made the table comparison fail before running the product loop. The polynomial comparison above uses a separate algorithm.

**Proved.** For any 512-byte exponent and 256-byte logarithm tables, [a packing function](../proofs/Layout.lean) constructs a mathematical memory that contains them. For any memory of byte values, the modeled lookup addresses lie within 17 pages and below the i32 limit. For any two bytes, the [array and address functions](../review/Layout.lean) agree if the memory contains those tables at the call. A counterexample at (1, 1) refutes agreement for arbitrary contents. Replay with `python3 tools/replay.py layout examples/layout.ent`.

**Follow-up.** The original layout proof uses mathematical functions transcribed by hand. Both [compiled contracts](TARGET.md#two-calls) now check decoding, initialization and execution of the exact images and use an independent polynomial specification. The Rust to MIR to Wasm translation and its relation to a production caller remain open.

### Triangle acceptance

A directed three-cycle has unit weights. Each of three integer coordinates, three jumps and three proposed flows takes a value in {−1, 0, 1}. The harness uses nine two-bit digits. It rejects 242,461 of 262,144 patterns as malformed before invoking the checker. The remaining 19,683 are all valid combinations.

| Test | Count |
| --- | ---: |
| `AxisFace::checked` accepts | 225 |
| Disagreement with edge signs and equal cyclic flows | 0 |
| Accepted pairs with nonminimal energy | 0 |
| Input and flow pairs with optimal coordinates, irrespective of witness quality | 5,265 |
| Nonoptimal pairs a sign-only reference would incorrectly accept | 1,014 |

The residuals sum to the negative sum of jumps. The sum of their absolute values is at least the absolute value of that sum. Satisfying the first two jumps exactly attains the bound on unbounded integer coordinates. This gives a separate optimum test. The last row weakens the reference rule only. No production code was edited. Rejecting a bad witness for optimal coordinates is correct.

The graph module includes a mutable stack pointer, 22 indirect call sites and a memory growth instruction. This comparison favors the product for the **first artifact contract**. It does not measure the difficulty of proving either program. See the [production path](QRISTAL.md) before extrapolating from triangle acceptance.

## Branch agreement and uncertainty

**Measured.** The [finite study](../experiments/finite.py) exhausts all 512 settings of a binary 2×2 matrix A, two-bit right-hand side b, two-bit output row F and constant bit c. For each setting it enumerates all four assignments and compares their output set with the witness rules. Unique, ambiguous and empty systems numbered 266, 78 and 168 respectively. All agreed. In 78 of the empty cases F still factored through A. Existence matters even if the rank test succeeds.

Taking **ordered pairs** of those systems gives 262,144 possible disjunctions. Exactly 124,754 have one output, 109,166 have two and 28,224 have none. Stopping when the first branch has one output would incorrectly certify 56,126 pairs. In 35,378 pairs both branches individually have unique but different outputs. The tests use the union of two independent feasible sets. Shared hidden variables across observations would require a joint constraint.

For the second study, world i has output i modulo two. Each of eight worlds may be outside the upper set, only in the upper set, feasible but unconfirmed, or confirmed. This exhausts 4⁸ nested triples of sets. The reference sees the actual feasible set. The decision procedure only sees lower and upper sets.

| Actual output set | Correctly decided | Unknown | Wrong decision |
| --- | ---: | ---: | ---: |
| One output | 350 | 7,330 | 0 |
| Two outputs | 30,625 | 26,975 | 0 |
| Empty | 1 | 255 | 0 |
| Total | 30,976 | 34,560 | 0 |

A singleton lower output alone gave 22,750 false uniqueness decisions. Two upper outputs alone gave 7,425 false ambiguity decisions. These counts describe a constructed space. They cannot estimate field error rates. The high abstention count makes a useful baseline for tighter bounds at the same soundness threshold.

## Upstream checks

**Measured.** The standard Qristal runner passed its four theorem groups (51, 71, 21, 9), audited 236 declarations and compared 96 shortened-code and 96 two-frame reference vectors. TLC 1.7.4 reproduced 20 expected counterexamples, 12 reachability probes and the five positive configurations below.

| Default configuration | Distinct states |
| --- | ---: |
| RecoveryProtocol | 12,708 |
| LatticeFrontier | 382 |
| GictBlockSchurEquivalence | 1,024 |
| GictUnifiedKernel | 1,960,000 |
| ChartAnytimeCertification | 14,068 |

A separate `--full` run also passed the four Lean groups (152 theorems, 236 declarations), 192 reference vectors, 20 expected counterexamples, 12 reachability probes and five positive TLC configurations. It replaced the block configuration with `GictBlockSchurEquivalenceFull.cfg`, producing 393,216 generated and 262,144 distinct states. The other four distinct counts were unchanged. The runner checks bounded models within their stated assumptions.

The initial run had no hax, Anneal or F* executables available. The [subsequent source study](SOURCE.md) used isolated toolchains on a common assertion and recorded each diagnostic.
