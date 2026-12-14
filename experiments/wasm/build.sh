#!/bin/sh
# Run from the Entalith root with a Git object source for the pinned Qristal revision.
set -eu
src=$(cd "${1:?pass a Qristal repository}" && pwd -P)
out=${2:?pass a fresh output directory}
rev=32a1f7aeb52f8fdc4203a1220038c009104d770a
export GIT_NO_REPLACE_OBJECTS=1
git -C "$src" cat-file -e "$rev^{commit}"
mkdir "$out"
out=$(cd "$out" && pwd -P)
mkdir "$out/input"
git -C "$src" archive "$rev" Cargo.toml Cargo.lock crates > "$out/input.tar"
tar -xf "$out/input.tar" -C "$out/input"
export RUSTUP_TOOLCHAIN=1.100.0
target=wasm32-unknown-unknown
unset RUSTFLAGS CARGO_ENCODED_RUSTFLAGS
export RUSTFLAGS="--remap-path-prefix=$out=/study"
rustc -Vv
mkdir "$out/harness"
cp experiments/wasm/probe.rs "$out/harness/probe.rs"
cat > "$out/harness/Cargo.toml" <<'TOML'
[workspace]

[package]
name = "measurement"
edition = "2024"
version = "0.0.0"
publish = false

[lib]
path = "probe.rs"
crate-type = ["cdylib"]

[features]
accumulate = []
graph = ["dep:qristal-vision"]

[dependencies]
qristal-codec = { path = "../input/crates/qristal-codec", default-features = false }
qristal-vision = { path = "../input/crates/qristal-vision", optional = true }

[profile.release]
panic = "abort"
codegen-units = 1
strip = "symbols"
TOML
cd "$out/harness"
cargo generate-lockfile --offline
compile() {
    cargo build --offline --locked --release --target "$target" --target-dir build "$@"
}
compile
cp "build/$target/release/measurement.wasm" ../product.wasm
compile --features accumulate
cp "build/$target/release/measurement.wasm" ../accumulate.wasm
compile --features graph
cp "build/$target/release/measurement.wasm" ../triangle.wasm

# Preserve a compiler-side view of the actual dependency for inspection.
# Textual MIR is a toolchain-specific research input, not a stable interchange.
cargo rustc --offline --locked --release --target "$target" --target-dir build \
    -p qristal-codec -- "--emit=mir=$out/codec.mir"
rustc -Vv > "$out/rustc-version.txt"
