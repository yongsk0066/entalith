# Entalith

[![Proof replay](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml)
[![Documentation](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml)

Entalith is an experimental verification language for composing proofs about existing programs. Write a short `.ent` plan, see which premise is missing and check a repair against the same goal in a fresh Lean 4 kernel.

**Can a decoder certify one answer while part of the search is unfinished?** Imagine two alignments explain the pixels in a damaged QR code. Alignment A gives byte `00`. Work on B stops. Certifying `00` for the image still requires evidence that B cannot produce a different byte.

**0.0.5 source release.** A plan can now apply a general theorem to reviewed inputs, check a [compiled Wasm product](docs/TARGET.md) and establish when a [two-job reader](docs/SEMANTICS.md#publication-safety) may publish a result. New claims and rules still require Lean. [User-written contracts and portable audits](docs/ROADMAP.md) are future work. Use the [source tree](CHANGELOG.md#005) with the pinned toolchain. No prebuilt package is required.

[Documentation](docs/README.md) · [Replay a decision](docs/REPLAY.md) · [Core](docs/CORE.md) · [Language](docs/LANGUAGE.md) · [Validation](docs/VALIDATION.md)

## Try a repair

Use Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases). These examples are self-contained once the pinned Lean toolchain is installed.

```sh
git clone https://github.com/yongsk0066/entalith.git
cd entalith
elan toolchain install "$(cat lean-toolchain)"
```

Run the unfinished plan. An exit code of 2 is expected.

```sh
python3 tools/replay.py reader17 examples/paused.ent
```

The diagnostic points to line 8 of [the plan](examples/paused.ent). The kernel checked all five steps through `Reader.Left`. The join still needs `Reader.Right`. The final review digest is omitted here.

```text
OPEN  reader17  Reader.GlobalBytes
Exposure 17, two permitted words, one byte under Reader.parse
line 8  join.branchB requires Reader.Right
rules   Reader.witness, Reader.realizeLeft, Reader.cover, Reader.partition, Reader.left
closure 35 statement, 107 total declarations
axioms  none
checked prefix  Reader.Witness, Reader.Realization, Reader.Coverage, Reader.Split, Reader.Left
```

Either supply a summary for B or reuse the witness from A and exclude a rival directly.

```sh
python3 tools/replay.py reader17 examples/covered.ent
python3 tools/replay.py reader17 examples/repair.ent
```

Both repairs establish `Reader.GlobalBytes` and exit with code 0. Add `--json` to compare their dependencies and axioms.

## Check a compiled function

```sh
python3 tools/replay.py product examples/product.ent
```

The [seven steps](examples/product.ent) start from a fixed 903-byte Wasm module. For every pair of i32 inputs the function multiplies their low bytes modulo 0x11D, returns normally and leaves memory unchanged in the [modeled execution](docs/TARGET.md). Memory starts at 17 pages and may grow. Each call requires the original table at the same addresses. A host write can change `product(1, 1)` from 1 to 0 without changing the module. To check a file as well, add `--artifact path/to/product.wasm`.

## What else can a plan establish?

| Question | Checked result |
| --- | --- |
| Can different hidden states yield the same answer? | [Binary certificates](docs/SEMANTICS.md#binary-certificates) prove one output, two competing outputs or no solution for a specified affine system |
| When may a paused computation publish? | [Finite protocol](docs/SEMANTICS.md#publication-safety) proves safety over all finite traces of two jobs and one epoch change. A stale report breaks a weaker guard |
| Which results transfer to existing work? | [Qristal proofs](docs/QRISTAL.md) supply graph optimality and a modeled recovery result. A [sensor plan](examples/sensor.ent) shares the projection rule without QR imports |

The [validation record](docs/VALIDATION.md) separates these proofs from finite measurements and rejected plans. The [Rust translation trials](docs/SOURCE.md), production caller and camera model leave additional obligations open.

Run `sh tools/check.sh` for the local checks. With Python alone, `python3 experiments/finite.py` compares exhaustive solutions with binary certificates and counts disagreements between individually unique branches. See the [study instructions](experiments/README.md) for optional inputs.

## Trust boundary

Treat the submitted plan and any supplied artifact bytes as untrusted. The reviewer selects a [goal and rule set](review/challenges.toml) and approves a [source lock](review/inputs.toml) independently of that plan. You must trust the host, launcher, auditor, reviewed sources and installed Lean 4.36.0 toolchain. See [security and trust](SECURITY.md) for the exact checks and limitations.

## Why a language?

A maintainer should be able to change a parser, keep the proofs that still apply and see exactly what needs to be established again. The [Why3 and Loom experiments](docs/COMPARISON.md) examine how obligations grow and how a choice of semantics can reverse an answer. Direct Lean currently gives the smallest proof dependency set for our reader. The [1.0 test](docs/ROADMAP.md#the-release-promise) requires evidence of useful [authoring and repair](docs/RESEARCH.md#authoring-and-repair) across two domains.

## Project guide

[Architecture](docs/ARCHITECTURE.md) maps the code. [Design decisions](docs/DECISIONS.md) and [research questions](docs/RESEARCH.md) explain the trade-offs. Read the [contribution rules](CONTRIBUTING.md) and [changes](CHANGELOG.md) before proposing a change.

## License

Choose either the [Apache License, Version 2.0](LICENSE-APACHE) or the [MIT License](LICENSE-MIT) (`Apache-2.0 OR MIT`).
