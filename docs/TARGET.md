# A contract for one Wasm export

`product(128, 2)` returns 29. This is the reduction of $X^8$ modulo $X^8+X^4+X^3+X^2+1$ (0x11D). Changing the modulus to 0x11B predicts 27. A memory edit can also change the answer without changing a single instruction.

## Replay

With the [pinned Lean](REPLAY.md) and Python 3.11 or later, check the reviewed image directly.

```sh
python3 tools/replay.py product examples/product.ent
```

To check a particular file, first [rebuild the measurement probes](../experiments/README.md) or supply the 903-byte product module separately. Set `module` to the actual path.

```sh
python3 tools/replay.py product examples/product.ent --artifact "$module" --json
```

Require exit 0, goal `Product.Contract`, policy `strict-constructive` and, for the second command, `matched_image` equal to `Product.image`. The [reviewed bytes](../review/ProductImage.lean) have SHA-256 `c33aacc10c185aa4d94d5c7e25ac2b0952cbfb971e262099b5bac814bcf9911a`. The launcher reads a supplied file once and reports its size and digest. The [kernel comparison](../audit/Kernel.lean) checks reflexivity at an equality between the reachable image declaration and the input packed as a natural number. Low bytes come first. A high 01 marker distinguishes trailing zeros. The command never executes the file. Without `--artifact` the claim covers the embedded image alone.

The [shared encoding](../encoding/Octets.lean) rejects non-bytes. Lean proves that two lists encoded successfully to the same number are equal. It also proves the length check, agreement of sequential and indexed reads after every valid prefix, and recovery of the next byte. These theorems apply to arbitrary lengths. They are checked separately from the product theorem. Reading the host file, transporting the list and running the approved encoder still belong to the trusted [launcher and auditor](../SECURITY.md#current-replay-boundary).

## Statement

**Proved in Lean 4.36.0** with `propext` and `Quot.sound`. [The root](../review/Product.lean) requires successful decoding, validation and a concrete initial memory satisfying the call precondition. In **every** 17-page memory containing the same 768 bytes at 1,048,576, and for every pair of i32 bit patterns, evaluation with 22 operation units returns normally, preserves the entire memory and returns the following natural value as an i32.

```text
remainder(0x11D, x mod 256, y mod 256)
```

Both zero shortcuts, wrapping i32 arithmetic, effective addresses, a trap and fuel exhaustion have explicit semantics. The contract excludes traps and exhaustion at this budget. Memory outside the segment may change between calls. The host must preserve or re-establish the table at each call. The freshly installed instance provides one witness.

## How the plan closes

| Evidence | Obligation |
| --- | --- |
| [Decode](../library/wasm/Decode.lean) | The exact fixed sections select a single exported function, unshared memory and one active data segment. Decode the actual instruction stream and check stack heights, delimiters, lengths and offsets. Compare with the [listing](../proofs/Product.lean) by reduction |
| [Initialize](../proofs/Product.lean) | Install the segment in zero-filled memory and prove the two indexed views agree with the resulting bytes |
| [Bounds](../proofs/Layout.lean) and [execution](../library/wasm/Machine.lean) | For any memory of the right size, symbolic execution yields the address-based lookup, even when the table contents are wrong |
| [Integrity](../proofs/Layout.lean) | At a valid prestate the address lookup equals the array lookup |
| [Arithmetic](../proofs/Field.lean) | The table passes a seed check, 511 successor checks and the inverse condition for nonzero bytes. [Induction on the logarithm](../library/LogTable.lean) proves multiplication for all pairs. [A separate proof](../library/Polynomial.lean) relates repeated reduced shifts to carryless multiplication followed by long division from degree 14 down to 8 |
| [Contract](../examples/product.ent) | Supply all five premises, including initialization and arithmetic, and reconstruct the independent root |

This proof reads its data from the image. It needs neither MIR nor the [exhaustive Node comparison](MEASUREMENTS.md#field-multiplication). The test that deletes the arithmetic step leaves `contract.field` open. The [controls](../tests/Product.lean) include unsupported bytes, a wrong length, malformed branch and stack, address overflow, insufficient pages and fuel, and nonzero high bits. Changing the first data bit still permits decoding. It changes the value at (1, 1). The [prestate counterexample](../proofs/Product.lean) also shows an in-bounds call returning zero after a host edit.

## Interpretation and limits

The model follows the WebAssembly Core [binary sections](https://webassembly.github.io/spec/core/binary/modules.html), [integer encodings](https://webassembly.github.io/spec/core/binary/values.html), [instructions](https://webassembly.github.io/spec/core/binary/instructions.html), [validation](https://webassembly.github.io/spec/core/valid/instructions.html), [instantiation](https://webassembly.github.io/spec/core/exec/modules.html) and [execution rules](https://webassembly.github.io/spec/core/exec/instructions.html). Their correspondence to these Lean definitions is a human review boundary.

The decoder accepts a fixed envelope with no imports, globals, start, calls or stores. The unused one-entry function table has no observable operation here. One empty-typed block, three i32 locals including arguments, two constant encodings and depth-zero branches suffice. Each executed instruction costs one unit except the block delimiter and two ends. The syntax admits no loop. Instantiation models successful host allocation. Resource failure of a real VM, host interleaving, compiler correctness, the Rust source, the graph export and production QR recovery are outside the claim. A reusable decoder and validation argument on another target remain [0.2 work](ROADMAP.md).
