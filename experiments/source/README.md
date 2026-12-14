# Compare Rust translations

Reproduce the [source study](../../docs/SOURCE.md) outside the Entalith build. Use fresh directories, trusted toolchains and an explicit [Qristal checkout](../README.md#optional-qristal-studies) named `q`. These compilers and dependency managers execute code and may download packages.

## Fix the input

Use Python 3.11+, Git and Rust 1.100.0. From the Entalith root run the following.

```sh
work=$(mktemp -d)
python3 experiments/source/prepare.py "$q" "$work/field"
rustc +1.100.0 --edition=2024 --crate-type=rlib --crate-name field_study \
  -O "$work/field/lib.rs" -o "$work/libfield_study.rlib"
rustc +1.100.0 --edition=2024 -O experiments/source/pairs.rs \
  --extern "field_study=$work/libfield_study.rlib" -o "$work/pairs"
"$work/pairs"
```

[The preparer](prepare.py) verifies the original Git blob and the assembled crate. Expect `lib.rs` SHA-256 `5708389f1d9e2cab1126f37e4a6771b6a9aefb8427fdfd663d57a88c8b0af673` and `131072 calls`. Keep the input and [assertion](contract.rs) identical across routes. When moving between machines, copy just the generated manifest and source, then recheck the hash.

## hax to Lean

Use the [0.5.0 release](https://github.com/pereq-dev/hax/releases/tag/cargo-hax-v0.5.0) with the [tool manager](https://pereq.dev/hax/manual/tools/), rustup and elan in a disposable environment. For the observed Apple Silicon run the Charon tool used Rust nightly 2026-09-17 with rustc-dev, rust-src and llvm-tools. Miri was absent. The generated package pins Lean 4.35.0 and has dependencies of its own.

```sh
(
  set -e
  cd "$work/field"
  cargo hax --version
  cargo hax tools install
  cargo hax into -v lean
  cd proofs/lean
  lake update
  lake build
  cat > Inspect.lean <<'LEAN'
import FieldStudy.Extraction
#check field_study.agrees
#print axioms field_study.agrees
#print axioms field_study.product
#print axioms field_study.remainder
LEAN
  lake env lean Inspect.lean
)
```

Inspect `FieldStudy/Extraction/Funs.lean`, `FieldStudy/Assumptions` and `FieldStudy/Verification/ProofObligations.lean`. Distinguish the type of the computation from a proof that the computation returns normally.

## hax to F*

The release binary alone lacked the legacy driver. Build the full [hax checkout](https://github.com/pereq-dev/hax/tree/a045d15a3bf43fe05096146f488668b521a4ae44) with its `setup.sh` in a disposable environment. We used OCaml 5.4.1, opam 2.6.1, Rust nightly 2025-11-08 and the matching driver and engine. Put those executables and [F* 2025.10.06](https://github.com/FStarLang/FStar/releases/tag/v2025.10.06) on PATH. Use absolute paths `hax` to that checkout and `hacl` to [HACL* b75b1a4](https://github.com/hacl-star/hacl-star/tree/b75b1a44f4663b369209f93fb6b5744b3a6a709b), as pinned by hax. Run both [checking modes](https://github.com/pereq-dev/hax/blob/a045d15a3bf43fe05096146f488668b521a4ae44/docs/manual/fstar/quick_start.md).

```sh
(
  set -e
  cd "$work/field"
  cargo hax --version
  cargo hax into -v --stats fstar
  cd proofs/fstar/extraction
  check_field() {
    fstar.exe --warn_error -331 --include "$hacl/lib" \
      --include "$hax/hax-lib/proof-libs/fstar/rust_primitives" \
      --include "$hax/hax-lib/proof-libs/fstar/core" \
      --include "$hax/hax-lib/proofs/fstar/extraction" \
      "$@" Field_study.Gf_rs.fst Field_study.fst
  }
  check_field --lax
  check_field
)
```

Expect 10 translated items. The final command failed at the log table update. A successful lax check is a preliminary type check only.

## Anneal capture

Use x86-64 Linux with glibc. Set `bundle` to the absolute root of the extracted [alpha toolchain](https://github.com/google/anneal/releases/tag/anneal-toolchain-f0489d845663-6f5c841a7b2cddad), including its own `rust` directory. Check the archive digest in the [study](../../docs/SOURCE.md#anneal). Set `anneal` to the absolute path of [the matching source](https://github.com/google/anneal/tree/f0489d845663878455604fc70e83fcebf484de7a). Use a new output directory for each selection. This exercises the MIR capture stage alone.

```sh
(
  set -e
  "$bundle/rust/bin/rustc" -Vv
  mkdir "$work/control"
  cp "$anneal/trusted/cargo-anneal/assets/scalar/lib.rs" "$work/control/"
  capture_item() {
    (cd "$work/$1" &&
      "$bundle/bin/anneal-rustc-capture" capture --crate-root lib.rs \
        --source-file lib.rs --crate-name "$2" --target x86_64-unknown-linux-gnu \
        --select "$3" --out-dir "$work/$3" --panic abort --sysroot "$bundle/rust")
  }
  capture_item control scalar zero
  capture_item field field_study remainder
  for item in agrees product gf_rs::gf_mul; do
    if capture_item field field_study "$item"; then
      echo "Reassess support for $item"
    else
      echo "Inspect the diagnostic for $item"
    fi
  done
)
```

Check each reason and the hashes before comparing runs. A missing library or an incompatible host cannot stand in for a language diagnostic. Keep generated code, logs and toolchains out of the public tree.
