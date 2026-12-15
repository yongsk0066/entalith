# Catch a change in a status byte

The [Rust crate](toggle.rs) stores one status byte. Its function `toggle(mask, delta)` flips bits using the low byte of `mask` and adds the low byte of `delta`, wrapping at 256. Try moving the addition before the XOR. Both builds return 255 and then 0 on the first two calls in the [trace](toggle.ent). One more observation distinguishes them.

## Build and verify

This crate builds with no Qristal, Lean, package dependencies or network access after installing the Rust toolchain and target. The audit separately needs the [Entalith installation](../../docs/AUDIT.md#prepare-once). Run from the repository root.

```sh
rustup toolchain install 1.100.0 --profile minimal --target wasm32-unknown-unknown
work=$(mktemp -d)
cargo +1.100.0 build --manifest-path experiments/status/Cargo.toml --offline --locked \
  --target wasm32-unknown-unknown --release --target-dir "$work/target"
image="$work/target/wasm32-unknown-unknown/release/toggle.wasm"
bin/entalith verify experiments/status/toggle.ent --expect experiments/status/goal.json \
  --artifact "$image" --bundle "$work/status.vproof"
bin/entalith audit "$work/status.vproof" --expect experiments/status/goal.json \
  --source experiments/status/toggle.ent
```

Require `ACCEPTED` and `AUDITED`. Compare the reported digest with the [separate goal](goal.json). This 85-byte file omits the table, data section, extra local and block. The trace fixes the location at byte 1,048,576. This address is a property of this build. The Rust type `AtomicU8` compiles to plain byte accesses here. The model has one unshared memory and no interleaving inside an invocation.

## Change the implementation

Run the [comparison](check.mjs) with Node.js and both toolchains installed. It builds both versions in a new directory, changing one expression in the Rust source. It checks both file digests before running them in Node.

```sh
node experiments/status/check.mjs
```

The third call starts after a host write of 129. The low bytes of the arguments are 1 and 255. Addition of 255 is subtraction of one modulo 256.

| Order | First operation | Second operation | Byte after a later call with `128, 1` |
| --- | --- | --- | ---: |
| Mask first | 129 XOR 1 = 128 | 128 − 1 = 127 | 0 |
| Add first | 129 − 1 = 128 | 128 XOR 1 = 129 | 2 |

**Proved in the execution model.** The original 12 events hold. The revised 12 events hold on the second file with the returns and byte observations shown above. Both versions use the same `execute` rule. No theorem, registry entry or image declaration specific to this crate enters the verifier.

**Checked by the driver.** The revised image fails the old digest check. Giving it the correct digest and a new label, while keeping the old observations, reaches the semantic check. Line 13 fails with `expected return 127, observed 129`. Correct the two returns and the two byte observations in the source and goal. Verification and independent audit then succeed.

**Measured on Node 26.15.0.** Reset the cell before each call. For all 16,777,216 triples of byte values, both modules returned and stored the predicted byte. The two versions disagreed on 14,537,728 triples. This enumeration covers one call per reset with byte arguments. The 12-event proofs cover the specified histories, including high bits and growth. They establish no general Rust refinement, concurrency guarantee, deployment identity or human authoring advantage.

## Review an in-place rebuild

The same command runs a [second comparison](session.mjs) using the public [review session](../../docs/SESSION.md). It keeps the same three filenames and resets each modification time to a fixed instant after each edit. Each write follows the preceding reply. The comparison checks the entire report against the corresponding source-only run.

| Source and independent goal | Wasm bytes | Expected result |
| --- | --- | --- |
| Original | Mask first | Approve and issue a packet |
| Original | Add first | Refuse the image digest before replay |
| Add first, original observations | Add first | Refuse the third return at line 13 |
| Add first, revised observations | Add first | Approve a different claim |
| Original restored | Mask first | Reconstruct the original result |

All five reports matched. Each of the three new packets matched the corresponding independent packet byte for byte. Neither refusal wrote a file. The last turn restored compiler products and verified the original program again. Timestamps and path names cannot stand in for the current program and goal. This control uses sequential updates. It cannot establish a coherent snapshot during concurrent writes.
