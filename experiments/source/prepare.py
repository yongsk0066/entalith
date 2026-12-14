"""Stage the same candidate source and contract for external translation trials."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
BLOB = "crates/qristal-codec/src/gf_rs.rs"
SHA = "c23aa7eb5f09c52641abe738811e3d5c9d82e3736c5300beb85284924542e429"
CRATE = "5708389f1d9e2cab1126f37e4a6771b6a9aefb8427fdfd663d57a88c8b0af673"


def prepare(checkout: Path, out: Path) -> None:
    lock = tomllib.loads((ROOT / "review/inputs.toml").read_text())
    revision = lock["qristal"]["commit"]
    source = subprocess.check_output(
        ["git", "--no-replace-objects", "cat-file", "blob", f"{revision}:{BLOB}"], cwd=checkout)
    if sha256(source).hexdigest() != SHA:
        raise ValueError("unexpected gf_rs.rs")
    # Retain the exact table initializer, static and function. Unrelated RS
    # operations would otherwise add allocations and other verification goals.
    start = source.index(b"const fn build_gf256_tables")
    end = source.index(b"#[inline]\npub fn gf_div")
    functions = source[start:end]
    probe = (ROOT / "experiments/wasm/probe.rs").read_bytes()
    wrapper = probe[probe.index(b"#[unsafe(no_mangle)]"):probe.index(b"// A directed triangle")]
    check = Path(__file__).with_name("contract.rs").read_bytes()
    crate = (b"extern crate self as qristal_codec;\n\npub mod gf_rs {\n" +
             functions + b"}\n\n" + wrapper + check)
    if sha256(crate).hexdigest() != CRATE:
        raise ValueError("review the changed wrapper or arithmetic contract")
    out.mkdir()
    (out / "Cargo.toml").write_text("""[workspace]

[package]
name = "field-study"
version = "0.0.0"
edition = "2024"
publish = false

[lib]
path = "lib.rs"
""")
    (out / "lib.rs").write_bytes(crate)
    print("source", revision, SHA)
    print("slice", sha256(functions).hexdigest())
    print("lib.rs", sha256(crate).hexdigest())


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
