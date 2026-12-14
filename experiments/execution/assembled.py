"""Rebuild the two unregistered programs with Binaryen's wasm-as."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

# Text is input to the external assembler only. Tests and the differential
# corpus use the exact outputs below and need no assembler installation.
PROGRAMS = {
    "nextByte": ("""(module
  (memory (export "memory") 1)
  (func (export "nextByte") (param i32 i32) (result i32)
    (i32.store8 (local.get 0) (local.get 1))
    (i32.load8_u offset=1 (local.get 0))))
""", bytes.fromhex("""
        0061736d01000000 01070160027f7f017f 03020100 0503010001
        071502066d656d6f72790200086e657874427974650000
        0a10010e00 200020013a0000 20002d0001 0b
    """)),
    "peek": ("""(module
  (memory 1)
  (table 1 1 funcref)
  (export "memory" (memory 0))
  (export "peek" (func 0))
  (data (i32.const 1) "*")
  (func (param i32 i32) (result i32)
    (local i32)
    (local.set 2 (i32.load8_u offset=1 (local.get 0)))
    (block $skip
      (br_if $skip (i32.eqz (local.get 1)))
      (i32.store8 (local.get 0) (local.get 1)))
    (local.get 2)))
""", bytes.fromhex("""
        0061736d01000000 01070160027f7f017f 03020100 04050170010101 0503010001
        071102066d656d6f72790200047065656b0000
        0a1e011c01017f 20002d00012102 02402001450d00200020013a00000b 20020b
        0b07010041010b012a
    """)),
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory")
    out = parser.parse_args().directory
    out.mkdir()
    for name, (source, expected) in PROGRAMS.items():
        wat, wasm = out / (name + ".wat"), out / (name + ".wasm")
        wat.write_text(source, encoding="ascii")
        subprocess.run(["wasm-as", wat.resolve(), "-o", wasm.resolve()], check=True)
        data = wasm.read_bytes()
        print(name, len(data), sha256(data).hexdigest())
        if data != expected:
            raise ValueError("different assembler output, check the version and inspect the file")
