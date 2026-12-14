# Entalith

Entalith is a proposed verification language for programs written in existing languages. It starts with a question from QR recovery. **If a decoder returns one answer before its budget runs out, what evidence would establish that no other answer was possible?**

Suppose two alignments explain the pixels. One forces the bytes `00` and the other forces `11`. Both local proofs are valid. A claim about the whole image needs a reason to exclude one alignment. Entalith aims to make that missing argument visible and check it against the input, implementation and returned result.

**Research stage.** The repository contains replayable studies and a proposed language design. There is no released verifier or `.ent` parser.

[Language example](docs/LANGUAGE.md) · [Semantics](docs/SEMANTICS.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

## Try the smallest study

Run with Python 3.11 or later. No external repository is required.

```sh
python3 experiments/finite.py
```

The script compares binary certificates with exhaustive solutions. It then combines pairs of branches and checks decisions under incomplete information. Look for `disagreeing_singletons`. It counts pairs in which each branch forces exactly one output and those outputs differ.

## What we know

- **Proved in Lean.** On a fixed finite graph, zero net flow at every vertex supplies the balance premise needed by an existing optimality theorem. A separate result makes existence explicit in a payload agreement theorem.
- **Measured in Wasm.** A compiled field product agreed with a polynomial reference on all 65,536 byte pairs. Changing one byte of exported memory changed one answer while the module bytes stayed identical.
- **Open.** The compiled execution contract, the connection to the production caller and coverage of real observations each need separate evidence.

See [measurements and controls](docs/MEASUREMENTS.md), [reproduction instructions](experiments/README.md) and [the Qristal case study](docs/QRISTAL.md).

## Why a language?

A maintainer should be able to change a parser, keep the proofs that still apply and see exactly what needs to be established again. Our [Why3 and Loom experiments](docs/COMPARISON.md) examine how obligations grow and how a choice of semantics can reverse an answer. The [1.0 release test](docs/ROADMAP.md#the-release-promise) requires an independent user and a second domain. Whether this workflow saves effort over direct Lean remains an [open comparison](docs/RESEARCH.md#authoring-and-repair).

## Project guide

[Design decisions](docs/DECISIONS.md) explain the current choices. [Research questions](docs/RESEARCH.md) define the comparisons that could change them. Read [contribution and documentation rules](CONTRIBUTING.md), [security and trust](SECURITY.md) and [changes](CHANGELOG.md) before proposing a change.
