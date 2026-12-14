# Reproducing the studies

Run from the Entalith root. The [measurement record](../docs/MEASUREMENTS.md) gives tool versions, expected counts and exclusions. Everything here is a research fixture. No command installs Entalith.

## Finite models

Python 3.11 or later suffices. This study uses only the Python standard library.

```sh
python3 experiments/finite.py
```

## Architecture studies

See the [isolated replay instructions](comparison/README.md) for a standalone Lean composition study and separate Why3 and Loom probes.

## Optional Qristal studies

Use a disposable directory and the public input below. An existing checkout at this exact commit also works. The two scripts extract committed inputs with Git into fresh directories and ignore uncommitted changes. Use a working path without spaces for the Rust flags.

```sh
work=$(mktemp -d)
q="$work/qristal"
git clone https://github.com/yongsk0066/qristal.git "$q"
git -C "$q" checkout --detach 32a1f7aeb52f8fdc4203a1220038c009104d770a
```

Use elan with Lean 4.36.0 installed. [The runner](lean/run.sh) builds both upstream modules and checks [the seven conclusions](lean/Bridge.lean). To repeat the policy control, in a temporary copy replace the `rw` block and `omega` in `split_sum` with `grind only`, retaining the two `simp only` lines. Run again with a fresh output name. Require an unapproved axiom diagnostic for `Classical.choice`.

```sh
sh experiments/lean/run.sh "$q" "$work/lean"
```

Use rustup with toolchain 1.100.0 and its wasm32-unknown-unknown target, tar and Node.js. The [build script](wasm/build.sh) creates an isolated Cargo workspace with path dependencies on the extracted crates. Review the manifest it generates. It builds offline. It remaps the output path to `/study` and strips symbols. The [comparison](wasm/check.mjs) expects the observed memory layout. Inspect a changed layout before using the mutation control.

```sh
sh experiments/wasm/build.sh "$q" "$work/wasm"
node experiments/wasm/check.mjs "$work/wasm"
```

For the inventory, put LLVM tools with Wasm support on PATH and inspect each module. Repeat the build in another new directory to compare digests and outputs.

```sh
for f in "$work/wasm/"*.wasm; do
    llvm-readobj --sections "$f"
    llvm-objdump -d "$f"
done
```

The optional upstream baseline needs Node, elan and Java. Its runner uses a checksum-pinned TLC jar. It may download the jar unless `TLA2TOOLS_JAR` points to a local copy. Use a disposable clean checkout. Inspect upstream code before running it.

```sh
(cd "$q" && node formal/verify-formal.mjs)
```
