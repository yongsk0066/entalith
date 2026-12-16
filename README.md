# Entalith

[![Proof replay](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/verification.yml)
[![Documentation](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/yongsk0066/entalith/actions/workflows/docs.yml)

Entalith is an experimental verification language for composing evidence about existing programs. Write a `.ent` contract, check it against an independently chosen goal and hand the derivation to someone who can replay it offline. A fresh Lean 4 kernel checks every completed proof.

**Two different words can justify one answer.** Suppose the possible readings are `01` and `10`. Neither bit is fixed, yet their XOR is always `1`. [This contract](contracts/parity.ent) proves the public answer and supplies a feasible input. A [separate Lean proof](proofs/Observation.lean) shows why claiming a unique word would fail.

**New in [0.8.0](CHANGELOG.md#080)** · [Check what survives a program change](experiments/application/README.md). A Rust program spells a byte as a literal. With one particular bit missing, a reader can still recover the original group of 32 inputs even after the writer reverses the input bits. [Which bit is missing matters](experiments/application/registry/README.md#which-bit-can-the-archive-lose). After folding case, `B` and `b` have the same record. [Check both answers](docs/CODEBOOK.md), including a proof that no single bank can be right in the last case.

**[Share a proof across files](docs/PROJECTS.md).** One board feeds an alarm and a maintenance indicator. Change one coefficient and the alarm becomes ambiguous. The maintenance indicator still has a proof. Find the first broken premise, repair the surviving claim and give it to a reviewer who has no saved state.

**Work with a paused search.** [Stop a search with work pending](docs/SAMPLING.md). A compiled sampler returns 20. Two different explanations fit that observation, and both give the byte `00`. Prove the answer after one witness by ruling out a rival. Widen the observed band at a new exposure and prove a conflict instead.

**Repair a proof.** [Compare two proof repairs](docs/REPAIR.md) under one fixed goal in the CLI, VS Code or Neovim. Inspect every change before choosing a route. For binary observations you can also request a candidate witness or row combination. Save and verify the actual edit. A reviewer can audit it with the editor and generator removed.

**Try a program change.** Two [73-byte Wasm files](experiments/editor/flag/README.md) write a ready flag and a payload. If the payload write traps, will the flag already be set? One order of stores violates the required observation. Entalith points to the fourth event. A separate proof can certify the failure itself.

[Language](docs/LANGUAGE.md) · [Projects](docs/PROJECTS.md) · [Codebooks](docs/CODEBOOK.md) · [Sessions](docs/SESSION.md) · [Sampling](docs/SAMPLING.md) · [Proof repair](docs/REPAIR.md) · [Editor setup](docs/EDITOR.md) · [Offline audit](docs/AUDIT.md) · [Validation](docs/VALIDATION.md) · [Roadmap](docs/ROADMAP.md) · [All documentation](docs/README.md)

## Verify a contract

Use Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases) on Linux or macOS. Install the pinned toolchain once. The commands below use its local installation directly.

```sh
git clone https://github.com/yongsk0066/entalith.git
cd entalith
elan run --install "$(cat lean-toolchain)" lean --version
bin/entalith explain contracts/parity.ent --expect goals/parity.json
```

The commands use the default branch. To reproduce [0.8.0](CHANGELOG.md#080), run `git switch --detach v0.8.0` after cloning and before installing Lean. An older bundle needs [its original reviewed checkout](docs/AUDIT.md#upgrade-from-07).

The first build can take tens of seconds. In a [15-request comparison](experiments/session/README.md#successive-reviews) on one Apple M2 Max, the median total fell from 190.84 seconds with separate commands to 34.56 seconds in a session, including preparation. Later replies in the session took a median of 1.66 seconds. In a [separate single-file comparison](docs/VALIDATION.md#fresh-verification-cost-for-the-same-contract), a fresh check of `reader17` took longer on 0.8 than on 0.7 in seven of eight pairs. The [editor](docs/EDITOR.md) keeps a separate analyzer for navigation. Each editor verification still starts with a clean build.

The [goal](goals/parity.json) fixes the alternatives, equations, interpretation and answer. The [source](contracts/parity.ent) must agree and provide a proof. `ACCEPTED` covers all satisfying binary assignments at epoch 6. The model cannot establish which physical readings are possible.

## Check what a reader can recover

```sh
work=$(mktemp -d)
bin/entalith project contracts/literals/project.json --expect goals/literals/roots.json \
  --bundle "$work/literals.vproof"
bin/entalith audit-project "$work/literals.vproof" --expect goals/literals/roots.json \
  --source contracts/literals/project.json
```

The reviewer selects [four questions](goals/literals/roots.json). The first uses [one partial record](contracts/literals/Bank.ent). The second restores the missing bit. The third changes the encoder. The fourth asks for [two conflicting witnesses](contracts/literals/CaseLoss.ent). Expect `ACCEPTED` and `AUDITED`. The proof checks all 256 rows of each supplied table. [Rebuilding the programs](experiments/application/registry/README.md#rebuild-and-compare) checks where the rows came from.

**Which bits should an archive store?** With the original or bit-reversing writer known, [the same 17 token positions](experiments/application/registry/README.md#how-many-bits-must-an-archive-keep) recover the input group for every byte. A separate Lean proof rules out all smaller fixed selections. Entalith checks all 338 reachable readings across both writers. Hide the writer and even the full token can be ambiguous.

[Replay the release files](experiments/application/HANDOFF.md). The join and literal tasks have Entalith packets. Separate Lean checks connect them to measured bytes. The two-axis address result uses a direct Lean study with no Entalith packet.

The [independent study](experiments/application/EFFORT.md) used ordinary observation contracts and direct Lean before this extension was available. One AI author and a separate AI recipient completed all twelve decisions. Initial results came sooner with Entalith. The two changes in each application took longer at the median. Human maintenance time remains untested.

## Reuse a proved observation

```sh
work=$(mktemp -d)
bin/entalith project contracts/board/project.json --expect goals/board/roots.json \
  --bundle "$work/board.vproof"
bin/entalith audit-project "$work/board.vproof" --expect goals/board/roots.json
```

The author supplies [four source files](contracts/board/project.json). The reviewer chooses [three questions](goals/board/roots.json). The first two answers depend on the same projection. The heartbeat is independent. Expect `ACCEPTED` and then `AUDITED`. The auditor reconstructs the proof in a separate kernel for each file. Try [changing the board](docs/PROJECTS.md#break-the-binding) and [comparing the work after each edit](experiments/projects/README.md).

[Infer the heartbeat locally](contracts/board/Pulse.ent) or [borrow its proof from a provider](docs/PROJECTS.md#export-only-the-projections). The question stays the same. The second version introduces a dependency on the provider. [Six translation theorems](experiments/projects/README.md#check-the-translation-itself) show exactly which data the verifier puts into the Lean propositions.

For repeated changes, a [session](docs/PROJECTS.md#recheck-an-edit) can keep compiled imports. In [seven requests](experiments/projects/README.md#what-paid-for-itself), the median total on the same Mac was 18.84 seconds in one session and 74.10 seconds in separate processes. Both issued six packets and refused the stale proof. Supplying an earlier packet helped explain what changed and reduced total time in three of five pairs.

See [two fields of a damaged record](experiments/checksum/README.md#recover-two-fields) for a case where one shared proof can fail while a separate answer is still recoverable.

## Review an edit

```sh
bin/entalith session <<'END'
{"source":"contracts/covered.ent","expect":"reader17"}
{"source":"contracts/exclude.ent","expect":"reader17"}
END
```

Both proofs establish the same public answer. The first request compiles 61 modules. The second restores those modules and checks a different derivation. [Issue a packet and audit it after shutdown](docs/SESSION.md#issue-and-independently-audit). For a larger example, [derive seven flags across five layouts](experiments/session/README.md#five-layouts-one-answer) using only a contract and a separate goal.

## Stop with work pending

The [independent goal](goals/sampling/reader.json) fixes the program digest, readings, candidate bytes and observation. Compare a [summary](contracts/sampling/early.ent), [complete search](contracts/sampling/complete.ent) and [direct exclusion](contracts/sampling/direct.ent). The following example uses the [reference bytes](experiments/sampling/Reference.lean). [Rebuild them from Rust](experiments/sampling/README.md#rebuild-the-programs) to check their origin separately.

```sh
work=$(mktemp -d)
python3 -ISB experiments/sampling/fixtures.py "$work/pair.wasm"
bin/entalith verify contracts/sampling/early.ent contracts/sampling/complete.ent \
  contracts/sampling/direct.ent --expect goals/sampling/reader.json --artifact "$work/pair.wasm"
```

All three prove the same unique byte. The early proof leaves candidate 2 pending. [Pause one job earlier](docs/SAMPLING.md#read-a-schedule) and the result stays open. [Compare the bounds](experiments/sampling/README.md#how-many-confirmations-are-lost) to see how a safe approximation can still lose valid answers. The proof covers the alternatives supplied by the reviewer. It cannot establish physical coverage or predict elapsed time.

## Try a repair

A reader has a witness under alignment A. Work on B stopped. To see the open slots without checking a proof, use the [shared analyzer](docs/ANALYSIS.md). Its result is advisory. The following command exits with code 2.

```sh
bin/entalith analyze contracts/paused.ent --expect reader17
```

Now check the prefix. The following command intentionally returns `OPEN` with exit code 2.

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

Both proofs establish the same goal. To see the exact edits for your copy, [prepare the analyzer](docs/EDITOR.md#prepare-the-analyzer) once per review. Skip the first line if you already prepared the default installation. If you chose a custom directory, pass the same `--prepared DIR` to both commands.

```sh
bin/entalith-lsp prepare
bin/entalith-repair contracts/paused.ent --expect reader17
```

The coverage route adds a declaration and its use. The exclusion route lists which steps can be removed. [Choose an edit in the CLI](docs/REPAIR.md#select-and-verify-the-edited-file) or [repeat it in an editor](docs/EDITOR.md#repair-and-hand-off). [Nine matched tasks](experiments/repair/README.md) include two cases that must remain unresolved. The [older plan reader](docs/REPLAY.md) remains available for `examples/`.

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

## Check what survives a trap

A function writes a byte at `x` and reads its neighbor. At the end of the first page the write succeeds, then the read traps. Is the written byte still there? Can the next call succeed?

```sh
work=$(mktemp -d)
python3 experiments/wasm/images.py neighbor "$work/neighbor.wasm"
bin/entalith verify contracts/neighbor.ent --expect goals/neighbor.json \
  --artifact "$work/neighbor.wasm" --bundle "$work/neighbor.vproof"
bin/entalith audit "$work/neighbor.vproof" --expect goals/neighbor.json
```

The [record](contracts/neighbor.ent) proves that address 65,535 contains 3 immediately after the trap. Growing memory by one page lets the next call return 0. The reviewer selects [the expected bytes and observations](goals/neighbor.json). This example needs no Rust installation or registration. [Write your own trace](docs/LANGUAGE.md#write-an-execution-trace) or change the expected observation to see where it fails.

## Check a compiled function

```sh
bin/entalith verify contracts/product.ent --expect product
```

The [seven steps](contracts/product.ent) reconstruct a [contract for a 903-byte Wasm function](docs/TARGET.md). For every pair of i32 inputs the function multiplies their low bytes modulo 0x11D, returns normally and preserves memory in the model. Each call requires an intact table. Add `--artifact path/to/product.wasm` to compare a file as well. The proof covers the specified wrapper and prestate. The production decoder and host runtime remain open.

[Two calls to the product](contracts/repeat.ent) and a [stateful accumulator](contracts/accumulate.ent) share the same [composition rule](docs/TARGET.md#two-calls). The latter overwrites one byte with its old value XOR the product. Each theorem covers arbitrary i32 inputs before and after permitted host changes. A [concrete session](contracts/session.ent) checks eleven events on the actual 937-byte accumulator file.

## Evidence and limits

The [paired edit study](experiments/authoring/README.md) checks direct Lean and `.ent` at the same goals. Explicit contracts cost more lines to extend on these fixtures. [Branch expansion](contracts/family.ent) removes repeated proof wiring. A broader authoring advantage remains an [open research question](docs/RESEARCH.md#authoring-and-repair).

Run `sh tools/check.sh` for the local proof suite. [The editor tests](experiments/editor/README.md#repeat-the-checks) compare the reports from both clients with clean CLI results. See [validation](docs/VALIDATION.md) for controls, upstream tests and measured limits. Review the [security boundary](SECURITY.md) before relying on a result. The host, Python driver, approved source lock, reviewed definitions and installed Lean toolchain must be trusted.

[Roadmap](docs/ROADMAP.md) · [Architecture](docs/ARCHITECTURE.md) · [Core](docs/CORE.md) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md)

## License

Choose either the [Apache License, Version 2.0](LICENSE-APACHE) or the [MIT License](LICENSE-MIT) (`Apache-2.0 OR MIT`).
