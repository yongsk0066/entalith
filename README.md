# Entalith

[![Proof replay](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml)
[![Documentation](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml)

Entalith is an experimental verification language for composing evidence about existing programs. Write a `.ent` contract, check it against an independently chosen goal and hand the derivation to someone who can replay it offline. A fresh Lean 4 kernel checks every completed proof.

**Two different words can justify one answer.** Suppose the possible readings are `01` and `10`. Neither bit is fixed, yet their XOR is always `1`. [This contract](contracts/parity.ent) proves the public answer and supplies a feasible input. A [separate Lean proof](proofs/Observation.lean) shows why claiming a unique word would fail.

**0.1.0 development version.** You can describe a new binary observation, supply a witness and combine multiple branches without editing Lean or the rule registry. [Reviewed imports](docs/LANGUAGE.md#reviewed-imports) also reach a compiled Wasm function and an interrupted reader. New mathematical rules still need proofs. The language and bundle format are experimental.

[Language](docs/LANGUAGE.md) · [Offline audit](docs/AUDIT.md) · [Validation](docs/VALIDATION.md) · [Roadmap](docs/ROADMAP.md) · [All documentation](docs/README.md)

## Verify a contract

Use Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases) on Linux or macOS. Install the pinned toolchain once. The commands below use its local installation directly.

```sh
git clone https://github.com/yongsk0066/entalith.git
cd entalith
elan run --install "$(cat lean-toolchain)" lean --version
bin/entalith explain contracts/parity.ent --expect goals/parity.json
```

Each invocation compiles the reviewed modules in a fresh directory. On our test machine this can take tens of seconds before the first result appears. See [audit timings](experiments/authoring/README.md#audit-cost-and-limits).

The [goal](goals/parity.json) fixes the alternatives, equations, interpretation and answer. The [source](contracts/parity.ent) must agree and provide a proof. `ACCEPTED` covers all satisfying binary assignments at epoch 6. The model cannot establish which physical readings are possible.

## Try a repair

A reader has a witness under alignment A. Work on B stopped. The following command intentionally returns `OPEN` with exit code 2.

```sh
bin/entalith explain contracts/paused.ent --expect reader17
```

The [missing argument](contracts/paused.ent#L11) is at line 11, column 52. The first five steps passed. The diagnostic begins with these lines.

```text
OPEN  reader17  Reader.GlobalBytes
Exposure 17, two permitted words, one byte under Reader.parse
11:52-53  join.branchB requires Reader.Right
affected  answer, payload
hint      try right to derive Reader.Right
```

Insert `claim b using right;` before the join and pass `b` as its last argument. Compare the [repair](contracts/covered.ent), [direct exclusion](contracts/exclude.ent) and [wrong exposure](contracts/stale.ent).

```sh
bin/entalith verify contracts/covered.ent contracts/exclude.ent --expect reader17
```

Both proofs establish the same goal. The [older plan reader](docs/REPLAY.md) remains available for `examples/`.

## Hand off evidence

Use a new output path. The reviewer supplies the expected goal and a trusted checkout independently. `audit` reconstructs the proof and checks the full result, including the assumptions and dependencies. To bind a particular source as well, pass `--source`.

```sh
work=$(mktemp -d)
bin/entalith verify contracts/recovery.ent --expect goals/recovery.json --bundle "$work/recovery.vproof"
bin/entalith audit "$work/recovery.vproof" --expect goals/recovery.json --source contracts/recovery.ent
```

Try [a telemetry model](contracts/telemetry.ent), [an impossible branch](docs/LANGUAGE.md#account-for-an-impossible-branch), [generate a candidate](experiments/authoring/README.md#suggest-a-certificate) or [write your own](docs/LANGUAGE.md#write-a-contract). `check` can report `TYPED` even for an incorrect witness. Use `verify`, `explain` or `audit` for a proof decision.

## Recover a bit from a checksum

A damaged three-byte record has two possible originals. Both set the flag we need. [The CRC32 example](experiments/checksum/README.md) proves that result. Keeping the lowest 15 checksum bits loses the guarantee. Keeping [seven specific bits](experiments/checksum/README.md#which-seven-bits-suffice) preserves it across 1,024 possible records.

```sh
bin/entalith explain experiments/checksum/record.ent --expect experiments/checksum/record.json
```

The kernel verifies the binary model. An exhaustive experiment relates it to running checksum implementations on 131,072 inputs.

## Check a compiled function

```sh
bin/entalith verify contracts/product.ent --expect product
```

The [seven steps](contracts/product.ent) reconstruct a [contract for a 903-byte Wasm function](docs/TARGET.md). For every pair of i32 inputs the function multiplies their low bytes modulo 0x11D, returns normally and preserves memory in the model. Each call requires an intact table. Add `--artifact path/to/product.wasm` to compare a file as well. The proof covers the specified wrapper and prestate. The production decoder and host runtime remain open.

## Evidence and limits

The [paired edit study](experiments/authoring/README.md) checks direct Lean and `.ent` at the same goals. Explicit contracts cost more lines to extend on these fixtures. [Branch expansion](contracts/family.ent) removes repeated proof wiring. A broader authoring advantage remains an [open research question](docs/RESEARCH.md#authoring-and-repair).

Run `sh tools/check.sh` for the local suite. See [validation](docs/VALIDATION.md) for controls, upstream tests and measured limits. Review the [security boundary](SECURITY.md) before relying on a result. The host, Python driver, approved source lock, reviewed definitions and installed Lean toolchain must be trusted.

[Architecture](docs/ARCHITECTURE.md) · [Core](docs/CORE.md) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md)

## License

Choose either the [Apache License, Version 2.0](LICENSE-APACHE) or the [MIT License](LICENSE-MIT) (`Apache-2.0 OR MIT`).
