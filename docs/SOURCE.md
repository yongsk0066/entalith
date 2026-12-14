# Can a source proof replace the product proof?

2026-12-14 · S07 · [Reproduce the trials](../experiments/source/README.md)

**Decision.** Keep the [exact Wasm contract](TARGET.md) in strict replay. The source trials identified a useful loop invariant and two translation limits. None established the source-level assertion for every input. Even that assertion would leave the compiled bytes and mutable memory unaccounted for.

**Scope of the comparison.** We supplied one unannotated Rust fixture to the three translation routes. For hax to Lean we built and inspected the generated code without writing proofs for it. For F* we checked the generated invariant and measure without strengthening them. For Anneal we kept the original ABI and conversions. The [separate arithmetic proof](#check-the-missing-arithmetic) used handwritten Lean. These differences prevent a comparison of proof effort or a general claim about tool capability. See the [proposed follow-up](RESEARCH.md#matched-effort).

## One assertion across three routes

[The fixture](../experiments/source/prepare.py) reads the pinned [Qristal source](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/gf_rs.rs) from Git. It retains the table initializer, static and multiplication function verbatim and adds the same [export](../experiments/wasm/probe.rs) in a standalone crate. The crate name, module surroundings and specification harness are experimental. No claim transfers automatically to the original crate.

For **all** pairs of unsigned 32-bit arguments, [`agrees`](../experiments/source/contract.rs) must return normally. It compares the table product with carryless multiplication on the low bytes followed by polynomial division modulo 0x11D. This checks the arithmetic projection of the target specification. The source oracle is hand-written. Translating it alongside the implementation leaves both the oracle interpretation and the translation to justify.

| Input | SHA-256 |
| --- | --- |
| Original source | `c23aa7eb5f09c52641abe738811e3d5c9d82e3736c5300beb85284924542e429` |
| Retained slice | `ae7d76a3f2f56beb4b4ac0fbfc736117c78b11f99470cebb0b3c1067d8c6b80f` |
| Same `lib.rs` on all routes | `5708389f1d9e2cab1126f37e4a6771b6a9aefb8427fdfd663d57a88c8b0af673` |

**Measured.** With optimized Rust 1.100.0 on Apple Silicon, [the driver](../experiments/source/pairs.rs) tested every byte pair twice, once without high bits and once with masks `0xffffff00` and `0x12345600`. All 131,072 calls returned. Only two high-bit patterns were tested per pair. The product at (128, 2) was 29, distinguishing it from the result 27 for 0x11B.

## hax with Lean

**Measured.** [hax 0.5.0](https://github.com/pereq-dev/hax/releases/tag/cargo-hax-v0.5.0) at `a045d15` used Charon nightly 2026.10.31, Aeneas `build-2b9e3ea` and hax-lean 0.3.41. The Apple Silicon release archive had SHA-256 `e6bbfd54c32de83638ac3570cc7eeb5cbb64ab07bbff0b27e634e6c010a67101`. Charon reported a fallback from Miri to the default rustc sysroot. Extraction and the generated Lean 4.35.0 build succeeded.

The generated `agrees` contains a monadic assertion. Its type ends in `RustM Unit`. The extractor reported zero function specifications and left the verification file for handwritten proofs. A successful build does not establish the assertion. The generated definitions of `agrees`, `product` and `remainder` each depend on `propext`, `Classical.choice` and `Quot.sound`. This dependency set is outside the [current policy](../SECURITY.md#current-replay-boundary). The result describes these definitions and versions only.

## hax with F*

**Measured.** The full hax toolchain at the same revision translated 10 of 10 items. With the [pinned F* and HACL* versions](https://github.com/pereq-dev/hax/blob/a045d15a3bf43fe05096146f488668b521a4ae44/flake.lock), the preliminary lax check passed. A normal F* 2025.10.06 check stopped at `Field_study.Gf_rs.fst` line 48 with error 19. The index obtained from `x` needs to be smaller than the length of the 256-entry logarithm array. No proof of the final assertion was obtained.

In the generated loop, the invariant is true, the test bounds `i` by 255 and the supplied decreasing measure is zero. For example, `i = 0, x = 256` meets that weak invariant and test but cannot index the array. The initial value is actually one. A useful invariant has to relate `x` to the recurrence. The [loop model](https://github.com/pereq-dev/hax/blob/a045d15a3bf43fe05096146f488668b521a4ae44/hax-lib/proof-libs/fstar/rust_primitives/Rust_primitives.Hax.fst#L125) also requires a decreasing measure. All array state, loop progress, machine-integer models and the equality with the oracle remain obligations for this route.

### Check the missing arithmetic

**Proved in Lean 4.36.0.** [A separate control](../proofs/Initializer.lean) models the shift, high-bit test and correction on natural numbers. Starting at one, the current value stays below 256 for any number of iterations. The intermediate shift stays below 512. For each of the 255 updates both exponent indices and the logarithm index are in range and all three values written agree with the locked segment. Every nonzero log slot has a corresponding iteration. The two final copies and the untouched zero slot also agree. Changing the modulus to 0x1D without its high bit breaks the range at iteration eight.

The [test suite](../tests/test_replay.py) replays these controls independently of the product proof. They require at most `propext`. This explains the missing arithmetic premise. It leaves mutation semantics, casts, translation correctness and the Rust source outside the proof.

## Anneal

**Measured.** The [alpha toolchain](https://github.com/google/anneal/blob/f0489d845663878455604fc70e83fcebf484de7a/docs/alpha.md) for cargo-anneal 0.2.0-alpha.18 required x86-64 Linux with glibc. A native macOS build of the capture tool also required Linux for driver authentication even with a Linux target. We repeated the study under local x86-64 emulation using QEMU 11.1.4, Debian kernel 6.12.117, the unmodified packaged capture binary and its Rust 1.98.0 nightly sysroot at `f8a08b688`. The guest had no network, disks or host directory mounts. The toolchain archive SHA-256 was `6f5c841a7b2cddada1d3663f88cf8001212da41b31d082b90ed6f9f8881e63b7`.

| Selection | Capture outcome |
| --- | --- |
| Supplied scalar control `zero` | Success |
| `agrees` | Unsupported dependency on the C ABI export |
| `product` | The adapter requires a non-variadic Rust ABI function |
| `gf_rs::gf_mul` | Unsupported core call for the conversion from u8 to usize via `From` |
| `remainder` | Success |

The two successful selections produced capture data and Lean input. They do not certify the computation. With the common root unsupported we did not submit a proof or obtain a receipt. Replacing the ABI or the conversions would change the subject. Review [Anneal's trust model](https://github.com/google/anneal/blob/f0489d845663878455604fc70e83fcebf484de7a/docs/trust-model.md) before proposing a transfer.

## Admission test

Revisit a source route when the same assertion can be proved with explicit library models, termination, translation assumptions and admissible dependencies. To replace the artifact result it must also cover the particular build, ABI and call prestate. The [bounded comparison](COMPARISON.md#one-bounded-computation) applies the same separation between translation, successful tool execution and a checked implication.
