# Entalith

Entalith is an experimental verification language for composing proofs about existing programs. It starts with a question from QR recovery. **If a decoder returns one answer before its budget runs out, what evidence would establish that no other answer was possible?**

Suppose two alignments explain the pixels. The reader finishes alignment A with byte `00`. Work on B stops. A proof for A can stand on its own, but the conclusion for the image still needs a reason to exclude a different byte from B. Entalith identifies that premise and lets you check a repair against the same goal.

**0.0.1 prototype.** A standalone Lean library and a restricted `.ent` plan reader can reconstruct a decision from registered theorems. You can choose an existing claim and compose its rules. Defining a new contract still requires Lean. The project has no published release.

[Replay a decision](docs/REPLAY.md) · [Core](docs/CORE.md) · [Language](docs/LANGUAGE.md) · [Validation](docs/VALIDATION.md) · [Roadmap](docs/ROADMAP.md)

## Try a repair

Use Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases) with Lean 4.36.0 installed. Run from the repository root. These plans need no external project.

```sh
python3 tools/replay.py reader17 examples/paused.ent
```

The expected exit code is 2. Line 8 reports `join.branchB requires Reader.Right`. The checked prefix includes agreement on A. There are two ways to finish.

```sh
python3 tools/replay.py reader17 examples/covered.ent
python3 tools/replay.py reader17 examples/repair.ent
```

The first supplies a summary covering B. The second keeps the witness and proves there is no feasible rival. Both conclude `Reader.GlobalBytes`. Add `--json` to inspect the declarations and axioms each proof uses. Select the challenge independently of any submitted file. Read the [trust boundary](SECURITY.md) before reviewing a plan.

## What we know

- **Proved in Lean.** We characterized when [lower and upper bounds](docs/SEMANTICS.md#what-the-bounds-determine) force a decision. We replayed original [Qristal theorems](docs/QRISTAL.md#theorem-reuse-in-001) for a fixed graph and a modeled exposure. A sensor example uses the same agreement rule without QR imports.
- **Measured in Wasm.** A compiled field product agreed with a polynomial reference on all 65,536 byte pairs. Changing one byte of exported memory changed one answer while the module bytes stayed identical.
- **Open.** The [lookup proof](docs/MEASUREMENTS.md#two-views-of-the-lookup) assumes an intact table in a mathematical memory. Decoding the actual module, proving the execution contract and connecting a production caller each need further evidence.

Run `sh tools/check.sh` for the local checks. With Python alone, `python3 experiments/finite.py` compares exhaustive solutions with binary certificates and counts disagreements between individually unique branches. See the [study instructions](experiments/README.md) for optional inputs.

## Why a language?

A maintainer should be able to change a parser, keep the proofs that still apply and see exactly what needs to be established again. The [Why3 and Loom experiments](docs/COMPARISON.md) examine how obligations grow and how a choice of semantics can reverse an answer. Direct Lean currently gives the smallest proof dependency set for our reader. The [1.0 test](docs/ROADMAP.md#the-release-promise) requires evidence of useful [authoring and repair](docs/RESEARCH.md#authoring-and-repair) across two domains.

## Project guide

[Architecture](docs/ARCHITECTURE.md) explains the implementation and its boundaries. [Design decisions](docs/DECISIONS.md) and [research questions](docs/RESEARCH.md) record what could change the plan. Review the [contribution and documentation rules](CONTRIBUTING.md), [security and trust](SECURITY.md) and [changes](CHANGELOG.md) before proposing a change.
