# Reproducing the studies

For current development start with [four public edits](handoff/README.md), [new caller builds](handoff/BUILDERS.md) and the [independent reader](handoff/WALKTHROUGH.md). [Compare setup with recurring costs](handoff/RESULTS.md) and [repeat a migration](../docs/COMPATIBILITY.md). The [outside comparison](handoff/REHEARSAL.md) has only been rehearsed on synthetic data.

Run from the Entalith root. The [measurement record](../docs/MEASUREMENTS.md) gives tool versions, expected counts and exclusions. These commands reproduce research fixtures. For contract and Core checks, start with [audit](../docs/AUDIT.md) and [validation](../docs/VALIDATION.md). The [authoring study](authoring/README.md) includes the first paired comparison, a separate candidate generator and a repeatable timing harness.

## Reproduce a handoff

[Audit the release files](application/HANDOFF.md) or [reissue a result](application/README.md). Compare direct Lean and ordinary Entalith on an interrupted join and a non-QR crate. Follow the [held-out changes](application/EFFORT.md) from disclosure to the recipient's decision. Separately check the [encoder](../docs/CODEBOOK.md) and [helper split](projects/SCOPE.md).

## Compare maintenance

Start with [the original costs](maintenance/COSTS.md#what-was-already-possible). Repeat the [machine comparisons](maintenance/COSTS.md#repeat-the-comparisons) separately from the [independent study](maintenance/PILOT.md), the [subsequent conflict diagnosis](maintenance/DIAGNOSIS.md) and the [human study proposal](maintenance/HUMAN.md). Use the [distribution guide](distribution/README.md) to rebuild the source archive and inspect the cross-platform checks.

## Review a change

[Change a shared proof](projects/README.md) and compare every result to a recipient's fresh reconstruction. Examine transitive dependencies, costs and the [protocol for independent authors](projects/AUTHORING.md). Check [caller returns](callers/README.md) at their captured values.

[Compare verification strategies](session/README.md) on consecutive edits, batches and independent audits. Check the editor queue, a raw goal decoder and strict continuations. [Verify a seven-bit observation](session/README.md#five-layouts-one-answer) from public input files alone. Use the [two caller studies](callers/README.md) to test how far the evidence reaches in an existing project.

## Decide a byte with work pending

[Rebuild the sampler and measure lost confirmations](sampling/README.md) on 225 fixed inputs. Recheck the executable scheduling transition, run a second export for a sensor and compare actual editor results with fresh replay.

## Compare repairs

[Run nine matched tasks](repair/README.md). Check an advisory repair against the saved proof, compare optional generation with a finite oracle, then test two examples where changing the claim would hide the problem. [Recover three low bits](repair/README.md#a-missing-byte-in-two-formats) from a missing byte and test how losing a parity bit changes the answer.

## Try the editor workflow

[Check the delivery model and run two clients](editor/README.md). Exercise a missing premise, a checksum witness and a changed Wasm image. Compare the results with fresh command-line processes and audit the repaired proofs after stopping the server. Try a [two-byte record](editor/flag/README.md) to see how the same required behavior can distinguish two implementations.

## Recover a flag from a partial record

The [checksum study](checksum/README.md) checks all records with two allowed headers and two payload bytes against Python zlib. It verifies the original contract, audits the bundle, removes one observed bit and checks the resulting refusals. With a local Go installation, append `--go` to compare a second implementation.

```sh
python3 -I experiments/checksum/check.py
```

[Recover two fields](checksum/README.md#recover-two-fields) using a shared projection or separate proofs. Check all sixteen single-bit losses, including two-input refutations for the ambiguous questions.

```sh
work=$(mktemp -d)
python3 -ISB experiments/checksum/fields.py --keep "$work/loss" --audit-all
python3 -ISB experiments/checksum/refute.py --compare "$work/loss"
```

## Finite models

Python 3.11 or later suffices. This study uses only the Python standard library.

```sh
python3 experiments/finite.py
```

## Execution studies

Follow the [execution instructions](execution/README.md) to replay exact joins, compare changed traces and exercise 17,016 binaries against Node. To write a first contract without compiling Rust, try an [unregistered module](../docs/LANGUAGE.md#write-an-execution-trace) or [extract either measured image](../docs/TARGET.md#replay).

For a complete source change outside Qristal, [build a standalone Rust crate](status/README.md) and check how changing the order of two operations affects the contract.

## Architecture studies

See the [isolated replay instructions](comparison/README.md) for a standalone Lean composition study and separate Why3 and Loom probes. The [Rust translation trials](source/README.md) use one source fixture for hax with Lean, hax with F* and Anneal.

## Optional Qristal studies

Use a disposable directory and the public input below. The Lean and Wasm runners also accept a repository containing this commit without a checkout. Both scripts extract committed inputs with Git into fresh directories and ignore uncommitted changes. Use a working path without spaces for the Rust flags.

```sh
work=$(mktemp -d)
q="$work/qristal"
git clone https://github.com/yongsk0066/qristal.git "$q"
git -C "$q" checkout --detach 32a1f7aeb52f8fdc4203a1220038c009104d770a
```

Use elan with Lean 4.36.0 installed. [The runner](lean/run.sh) builds both upstream modules and checks [the seven conclusions](lean/Bridge.lean). To repeat the policy control, in a temporary copy replace the `rw` block and `omega` in [the shared flow lemma](../adapters/qristal/Flow.lean) named `split_sum` with `grind only`, retaining the two `simp only` lines. Run again with a fresh output name. Require an unapproved axiom diagnostic for `Classical.choice`.

```sh
sh experiments/lean/run.sh "$q" "$work/lean"
```

Use rustup with toolchain 1.100.0 and its wasm32-unknown-unknown target, tar, Node.js and LLVM 22.1.8 with Wasm support on PATH. The [build script](wasm/build.sh) creates an isolated Cargo workspace with path dependencies on the extracted crates. Review the manifest it generates. It builds offline. It remaps the output path to `/study` and strips symbols. The [comparison](wasm/check.mjs) expects the observed memory layout. Inspect a changed layout before using the mutation control.

```sh
sh experiments/wasm/build.sh "$q" "$work/wasm"
node experiments/wasm/check.mjs "$work/wasm"
node experiments/wasm/inspect.mjs "$work/wasm"
```

The second check compares `codec.mir`, the table, all three modules and their disassembly with the [reviewed inventory](wasm/inspection.json). It compares both field wrappers with a lookup using the MIR allocation on all byte pairs. Use `--print` after the directory to inspect a new inventory without approving it. Repeat the build in another new directory and run both checks there. Inspect the instruction streams and the source-side function directly with the following commands.

```sh
sed -n '/^fn gf_mul(/,/^}/p' "$work/wasm/codec.mir"
for f in "$work/wasm/"*.wasm; do
    llvm-readobj --sections "$f"
    llvm-objdump --no-show-raw-insn -d "$f"
done
```

The optional upstream baseline needs the pinned revision checked out, plus Node, elan and Java. Its runner uses a checksum-pinned TLC jar. It may download the jar unless `TLA2TOOLS_JAR` points to a local copy. Use a disposable clean checkout. Inspect upstream code before running it.

```sh
(cd "$q" && node formal/verify-formal.mjs)
(cd "$q" && JAVA_TOOL_OPTIONS="-XX:ActiveProcessorCount=5 -Xmx3G" node formal/verify-formal.mjs --full)
```
