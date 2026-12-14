"""Reproduce an example file without Rust, Node or access to a checkout of Qristal."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def measured(subject: str, source: bytes) -> bytes:
    words = re.findall(rb"^  0x([0-9a-f]+)", source, re.M)
    packed = b"".join(bytes.fromhex(word.decode())[::-1] for word in words)
    if not packed.endswith(b"\x01"):
        raise ValueError("missing image marker")
    image = packed[:-1]
    record = json.loads((HERE / "inspection.json").read_bytes())[subject]
    if hashlib.sha256(image).hexdigest() != record["sha256"]:
        raise ValueError("image differs from the build inventory")
    return image


def neighbor() -> bytes:
    # A third, unregistered module. Store the low byte of y at x, then
    # return the byte at x+1. A store can complete before a load traps.
    return bytes.fromhex("""
        0061736d01000000
        01 07 0160027f7f017f
        03 02 0100
        04 05 0170010101
        05 03 010001
        07 15 02 06 6d656d6f7279 0200 08 6e65696768626f72 0000
        0a 15 01 13 01017f 2000 2001 3a0000 0240 0b 2000 2d0001 0b
        0b 07 010041010b012a
    """)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = {"accumulate": "Accumulator", "product": "Product"}
    parser.add_argument("name", choices=[*names, "neighbor"])
    parser.add_argument("output", type=Path, help="new file")
    args = parser.parse_args()
    if args.name == "neighbor":
        data = neighbor()
    else:
        src = ROOT / "review" / f"{names[args.name]}Image.lean"
        data = measured(args.name, src.read_bytes())
    with args.output.open("xb") as destination:
        destination.write(data)
    print(len(data), hashlib.sha256(data).hexdigest(), args.output)
