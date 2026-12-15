# Verifying a Wasm invocation

The [product](../contracts/repeat.ent) and [accumulator](../contracts/accumulate.ent) use the same multiply block. `product(128, 2)` returns 29 because $X^8$ reduces to $X^4+X^3+X^2+1$ modulo 0x11D. The accumulator XORs that result into a byte visible to the host. Starting at zero, `accumulate(128, 2)` leaves 29 there. A second call `accumulate(1, 1)` returns 28. A host can change that result between calls.

Choose a claim before collecting evidence.

| Question | Independent goal | Evidence |
| --- | --- | --- |
| Does a particular sequence of observations hold on these bytes? | A [trace goal](../goals/session.json) including the digest, ABI, build label and events | [One execution](../contracts/session.ent) from instantiation, including growth and host writes. The file is required |
| What holds for **all inputs** to the two compiled wrappers? | `repeat` or `accumulate` | [Two calls](#two-calls) for every permitted prestate and intervening change. Each goal contains its own exact image |
| Does one public byte follow from all candidates yielding an observed return? | [A sampling goal](../goals/sampling/reader.json) with an export, candidate readings, band and required answer | A [sampler implementation proof](SEMANTICS.md#from-bytes-to-possible-worlds) plus either direct exclusion or coverage under an interrupted schedule. Supply the file |
| Does the original read-only contract still hold? | `product` | The original [seven steps](../contracts/product.ent), also available through the plan launcher |

## Replay

With [Lean and Python installed](AUDIT.md#prepare-once), run these commands from the checkout. The [utility](../experiments/wasm/images.py) extracts the two measured files from their reviewed image declarations and checks each against the [build inventory](../experiments/wasm/inspection.json). Use [fresh builds](../experiments/README.md#optional-qristal-studies) to test the toolchain.

```sh
work=$(mktemp -d)
python3 experiments/wasm/images.py product "$work/product.wasm"
python3 experiments/wasm/images.py accumulate "$work/accumulate.wasm"
bin/entalith verify contracts/repeat.ent --expect repeat --artifact "$work/product.wasm"
bin/entalith verify contracts/accumulate.ent --expect accumulate --artifact "$work/accumulate.wasm"
bin/entalith explain contracts/session.ent --expect goals/session.json --artifact "$work/accumulate.wasm"
```

For a shorter [first trace](LANGUAGE.md#write-an-execution-trace), use the unregistered 88-byte `neighbor` example. For the original `Product.Contract`, the plan launcher still works.

```sh
python3 tools/replay.py product examples/product.ent
```

To check a particular file, first [rebuild the measurement probes](../experiments/README.md) or supply the 903-byte product module separately. Set `module` to the actual path.

```sh
python3 tools/replay.py product examples/product.ent --artifact "$module" --json
```

Require exit 0, goal `Product.Contract`, policy `strict-constructive` and, for the second command, `matched_image` equal to `Product.image`. The [reviewed bytes](../review/ProductImage.lean) have SHA-256 `c33aacc10c185aa4d94d5c7e25ac2b0952cbfb971e262099b5bac814bcf9911a`. The launcher reads a supplied file once and reports its size and digest. The [kernel comparison](../audit/Kernel.lean) checks reflexivity at an equality between the reachable image declaration and the input packed as a natural number. Low bytes come first. A high 01 marker distinguishes trailing zeros. This comparison uses only the statement dependencies, before any plan step. The command never executes the file. Without `--artifact` the claim covers the embedded image alone.

The [shared encoding](../encoding/Octets.lean) rejects non-bytes. Lean proves that two lists encoded successfully to the same number are equal. It also proves the length check, agreement of sequential and indexed reads after every valid prefix, recovery of the next byte and uniqueness of the byte count for a given nonzero suffix. These theorems apply to arbitrary lengths. They are checked separately from the product theorem. Reading the host file, transporting the list and running the approved encoder still belong to the trusted [launcher and auditor](../SECURITY.md#current-replay-boundary).

## Statement

**Proved in Lean 4.36.0** with `propext` and `Quot.sound`. [The root](../review/Product.lean) requires successful decoding, validation and a concrete initial memory satisfying the call precondition. The instance starts with exactly 17 pages, one 768-byte segment at 1,048,576 and no imports. In **every** modeled memory of at least 17 pages containing the same 768 bytes at 1,048,576, and for every pair of i32 bit patterns, evaluation with 22 operation units returns normally, preserves the entire memory and returns the following natural value as an i32.

```text
remainder(0x11D, x mod 256, y mod 256)
```

Both zero shortcuts, wrapping i32 arithmetic, effective addresses, a trap and fuel exhaustion have explicit semantics. The contract excludes traps and exhaustion at this budget. Memory outside the segment may change between calls. The host must preserve or re-establish the table at each call. The freshly installed instance provides one witness. [Prefix-preserving growth](../proofs/Product.lean) preserves the call precondition. The host may grow memory between calls. We make no promise that a particular host allocation will succeed.

## How the plan closes

| Evidence | Obligation |
| --- | --- |
| [Decode](../library/wasm/Module.lean) | Check section and body sizes against the consumed bytes. Read the memory minimum, signed segment offset, data length and data. Decode [instructions](../library/wasm/Decode.lean), check the restricted stack heights and compare the result with the [listing](../proofs/Product.lean) by reduction |
| [Initialize](../proofs/Product.lean) | Use the decoded fields to allocate and initialize memory. Prove the size, bounds and every installed byte for any successful instantiation of this form. Check the initial layout independently and prove the two indexed views agree |
| [Bounds](../proofs/Layout.lean) and [execution](../library/wasm/Machine.lean) | For any memory of the right size, symbolic execution yields the address-based lookup, even when the table contents are wrong |
| [Integrity](../proofs/Layout.lean) | At a valid prestate the address lookup equals the array lookup |
| [Arithmetic](../proofs/Field.lean) | The table passes a seed check, 511 successor checks and the inverse condition for nonzero bytes. [Induction on the logarithm](../library/LogTable.lean) proves multiplication for all pairs. [A separate proof](../library/Polynomial.lean) relates repeated reduced shifts to carryless multiplication followed by long division from degree 14 down to 8 |
| [Contract](../examples/product.ent) | Supply all five premises, including initialization and arithmetic, and reconstruct the independent root |

This proof reads its data from the image. It needs neither MIR nor the [exhaustive Node comparison](MEASUREMENTS.md#field-multiplication). The test that deletes the arithmetic step leaves `contract.field` open. The [controls](../tests/Product.lean) include unsupported bytes, a wrong length, malformed branch and stack, address overflow, insufficient pages and fuel, and nonzero high bits. Changing the first data bit still permits decoding. It changes the value at (1, 1). The [prestate counterexample](../proofs/Product.lean) also shows an in-bounds call returning zero after a host edit.

## Which changes matter?

The decoder now carries the layout into instantiation. The independent requirement in `LayoutOK` fixes what the first instance must look like. Neither equality of the module bytes nor the arithmetic lemma alone establishes that the table survives a host edit.

| Change | Lean control | [Node comparison](../experiments/wasm/check.mjs) against 65,536 products |
| --- | --- | ---: |
| Grow the original memory by one page between calls | The original precondition persists | 0 differences |
| Change byte 32 from 17 to 18 | Instantiates with 18 pages and fails the initial layout requirement | 0 differences |
| Change byte 128 from 0x80 to 0x81 | Installs at 1,048,577 and fails the initial layout requirement. The call at (2, 2) returns 0 | 64,781 differences |

Both edited files remain well-formed. The [tests](../tests/Product.lean) refute their contracts even when each changed image is itself the input to the decoder. A separate file comparison rejects both edits against the original image.

## Two calls

The [interface](../library/wasm/Contract.lean) separates initial layout, the predicate required at each call, the normal postcondition and a relation on host changes. `verify` derives a total call rule by discharging a finite evaluation condition. `compose` uses that rule twice. The first call must produce a result even if the caller supplies no intervening change. The caller can choose the second pair of inputs after seeing the first result. `link` ties both calls to the same bytes, decoded code and successful instantiation.

Both [contracts](../review/Invocation.lean) start with 17 pages, a single 768-byte segment at 1,048,576 and a zero byte immediately after it. Each accepts **any** page-sized prestate of 17 through 65,536 pages with those table bytes intact. For every two i32 bit patterns `x` and `y`, let `p` be the polynomial result above.

| Export | Postcondition on the full i32 and memory | Sufficient operation budget |
| --- | --- | ---: |
| `product` | returns `p` and preserves all memory | 22 |
| `accumulate` | returns `old[1049344] XOR p` and replaces exactly that byte with the result, even when unchanged | 33 |

[One proof](../proofs/Product.lean) joins the two zero branches and the nonzero path. It retains the actual memory, a spare instruction budget and the computed temporary. Each [continuation](../proofs/Invocation.lean) uses this summary with its own setup and finish. The external two-call statements quantify over unbudgeted runs.

Between calls `FieldABI.Host` admits a page-sized extension preserving the old prefix, an in-bounds byte write outside [1,048,576, 1,049,344), a same-size state whose table has been checked again, or a composition of these changes. A restored table can qualify by the third rule. A write to the accumulator cell is legal. The next call uses its new value. For the universal result the extension may contain arbitrary new bytes. A trace models successful host growth with zero-filled new pages.

The [counterexample](../tests/Invocation.lean) changes byte 1,048,576 to zero between calls. The second result is 29 and the claimed postcondition requires 28. This edit violates the frame premise. A [trace](../library/wasm/Trace.lean) can still prove the observed 29. Removing the frame proof leaves `compose.frame` open. Passing the first call proof in its place fails at the type comparison.

## Supported binary grammar

The [grammar](../encoding/Grammar.lean) interprets each production both as a relation on byte lists and as a parser over marked integers. Its proof relates consumption of an arbitrary prefix to the remaining cursor. Framing checks exact sizes. Payloads consume exactly the declared number of bytes. A prefix parser must work before any suffix. The separate `Document` rule checks for an optional final section only at the end of a whole file. A partial or unrecognized trailer fails. `decoder_correspondence` in [Module](../library/wasm/Module.lean) proves that for any successfully encoded byte list the decoder returns `some m` exactly when the list describes `m` and its code satisfies the declarative typing rules. Both interpretations share the productions, so a mistake in the chosen grammar could affect both.

- Standard magic and version 1, then sections `1 3 [4] 5 7 10 [11]` in order. Square brackets mark optional sections. One type `(i32, i32) → i32`, one function of that type and one unshared 32-bit memory without a declared maximum. The memory minimum is at most 65,536 pages. The optional table has a single funcref entry and maximum 1. No operation accesses it.
- Exactly two exports in order, `memory` and a function with a different, printable, nonempty ASCII name. The source language further restricts it to an identifier. Without a data section all bytes start at zero. A data section contains one active segment with an `i32.const` offset in memory zero. A segment may decode successfully and still fail to fit.
- Zero or one additional i32 local. A straight-line body can include a single empty-typed block. Operand stacks are empty at both block boundaries. Only `br_if 0` in the block can jump and its sole operand is the condition. The function ends with exactly one value.
- The [instructions](../library/wasm/Decode.lean) are `i32.const`, `local.get`, `local.set`, `local.tee`, `i32.and`, `i32.add`, `i32.xor`, `i32.eqz`, `i32.load8_u`, `i32.store8` and the conditional branch. Local indices 0 and 1 refer to arguments. Index 2 requires the extra declaration. Local indices, natural byte alignment and label depth use one byte. Section lengths, function body length, memory minimum, function name length, memory offsets and data length use unsigned LEB32. Constants use signed LEB32 with the resulting i32 bit pattern. Both allow redundant groups up to five bytes with the required unused bits. Other fixed fields require the exact bytes in the grammar.

The [two assembler examples](../experiments/execution/README.md#assemble-your-own-file) show both ends of this grammar. `nextByte` omits all four optional pieces. `peek` uses a local and a conditional exit, and keeps the table and segment.

## Evaluation and traps

[Stack checking](../library/wasm/Typing.lean) agrees in both directions with the inductive typing judgments. [Progress and totality](../library/wasm/Execution.lean) exclude malformed instruction contexts for typed programs. The unbudgeted relation uses the [machine](../library/wasm/Machine.lean) for individual operations and a separate out-of-bounds predicate for faults. Effective-address addition does not wrap. `i32.add` wraps at 32 bits.

| Outcome | Meaning |
| --- | --- |
| Return | Exactly one result and the resulting memory |
| Trap | A memory access is out of range. Earlier stores persist. The host can make another call |
| Exhaustion | The evaluator ran out of operation units. It establishes no program result |
| Divergence | Exhaustion at every finite budget. `terminates` rules it out in this loop-free typed fragment |
| Invalid | An ill-formed machine context. Unreachable from a well-typed invocation |

Each executed instruction costs one unit. Block delimiters and ends cost zero. For every derivation `Executes.budget` gives the exact outcome at **any** fuel, including early exits. At most the static number of operations suffices. `evaluation_iff` reconstructs a derivation from a completed run. `Executes.unique` fixes both cost and outcome. The [trace contract](../library/wasm/Trace.lean) chains these derivations with host events, even across traps. `Trace.checked` proves both the observation contract and admission to the 128-operation profile. `Trace.complete` requires both. The observation contract itself contains no operation limit.

## Alternative histories

The [branch rule](../library/wasm/Branch.lean) asks if **both** events at each fork can occur as specified, with each one starting from the incoming memory. Every leaf must satisfy the same continuation. A failed alternative remains an obligation even if its sibling succeeds. An expected trap can satisfy an event and pass its actual memory to the continuation. This rule compares alternatives. It does not claim that one host executed both in a single history or that the implementation is nondeterministic.

[One application](../tests/Invocation.lean) gives two possible first calls and two writes to different adjacent bytes. The second invocation must work in all four resulting states. The [timings](../experiments/execution/README.md#branch-joins) use an independent integer fixture. Branching currently requires a Lean proof.

## Interpretation and limits

The model follows the WebAssembly Core [binary sections](https://webassembly.github.io/spec/core/binary/modules.html), [integer encodings](https://webassembly.github.io/spec/core/binary/values.html), [instructions](https://webassembly.github.io/spec/core/binary/instructions.html), [validation](https://webassembly.github.io/spec/core/valid/instructions.html), [instantiation](https://webassembly.github.io/spec/core/exec/modules.html) and [execution rules](https://webassembly.github.io/spec/core/exec/instructions.html). Relating those standards to these Lean definitions remains a human review boundary. The [engine comparison](../experiments/execution/README.md#binary-comparison) samples that boundary.

This fragment excludes imports, custom sections, globals, start functions, loops, nested control, function calls, concurrency and host interleaving within a call. It assumes successful allocation where specified. The proofs concern these binaries and the modeled ABI. A source build label supplies no proof of compiler provenance. The Rust implementation, the graph probe, real QR caller, embedding runtime, allocation failures and unobserved host behavior remain outside the result.
