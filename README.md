# Entalith

[![Proof replay](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml)
[![Documentation](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml)

Entalith is an experimental verification language for composing proofs about existing programs. Write a short `.ent` plan, see which premise is missing and check a repair against the same goal in a fresh Lean 4 kernel.

**Can a decoder certify one answer while part of the search is unfinished?** Imagine two alignments explain the pixels in a damaged QR code. Alignment A gives byte `00`. Work on B stops. Certifying `00` for the image still requires evidence that B cannot produce a different byte.

**0.0.1 prototype.** Today you can combine registered Lean theorems using a restricted plan grammar. New claims and rules still require Lean. The [roadmap](docs/ROADMAP.md) covers user-written contracts, verification of compiled code and portable audit bundles. There is no packaged release.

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

## What we know

- **Proved in Lean.** We characterized when [lower and upper bounds](docs/SEMANTICS.md#what-the-bounds-determine) force a decision. We replayed original [Qristal theorems](docs/QRISTAL.md#theorem-reuse-in-001) for a fixed graph and a modeled exposure. A sensor example uses the same agreement rule without QR imports.
- **Measured in Wasm.** A compiled field product agreed with a polynomial reference on all 65,536 byte pairs. Changing one byte of exported memory changed one answer while the module bytes stayed identical.
- **Open.** The [lookup proof](docs/MEASUREMENTS.md#two-views-of-the-lookup) assumes an intact table in a mathematical memory. Decoding the actual module, proving the execution contract and connecting a production caller each need further evidence.

Run `sh tools/check.sh` for the local checks. With Python alone, `python3 experiments/finite.py` compares exhaustive solutions with binary certificates and counts disagreements between individually unique branches. See the [study instructions](experiments/README.md) for optional inputs.

## Trust boundary

The submitted plan is the only untrusted input. The reviewer selects a [goal and rule set](review/challenges.toml) and approves a [source lock](review/inputs.toml) independently of that plan. You must trust the host, launcher, auditor, reviewed sources and installed Lean 4.36.0 toolchain. See [security and trust](SECURITY.md) for the exact checks and limitations.

## Why a language?

A maintainer should be able to change a parser, keep the proofs that still apply and see exactly what needs to be established again. The [Why3 and Loom experiments](docs/COMPARISON.md) examine how obligations grow and how a choice of semantics can reverse an answer. Direct Lean currently gives the smallest proof dependency set for our reader. The [1.0 test](docs/ROADMAP.md#the-release-promise) requires evidence of useful [authoring and repair](docs/RESEARCH.md#authoring-and-repair) across two domains.

## Project guide

[Architecture](docs/ARCHITECTURE.md) maps the code. [Design decisions](docs/DECISIONS.md) and [research questions](docs/RESEARCH.md) explain the trade-offs. Read the [contribution rules](CONTRIBUTING.md) and [changes](CHANGELOG.md) before proposing a change.

## License

Choose either the [Apache License, Version 2.0](LICENSE-APACHE) or the [MIT License](LICENSE-MIT) (`Apache-2.0 OR MIT`).
