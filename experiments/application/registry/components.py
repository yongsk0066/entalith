"""Inspect validated modules and reproduce the two independent filter images."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PINS = {
    "retain": "60c99a7bcbe4b71b7f8dc949ff1d2a3aaf1fa62cfd08a394579c9b365446a925",
    "equal": "266cf43bb64ce31f514c3a0d851b5380840aafb9b163787ed5f4874ff8190155",
}


def images(folder):
    source = (HERE.parent / "Consumer.lean").read_text("utf-8")
    for name, expected in PINS.items():
        encoded, = re.findall(rf"^def {name}Image : Nat :=\s+0x([a-f0-9]+)$", source, re.M)
        n = int(encoded, 16)
        raw = n.to_bytes((n.bit_length() + 7) // 8, "little")
        if raw[-1] != 1 or sha256(raw[:-1]).hexdigest() != expected:
            raise ValueError("unexpected component image")
        path = folder / (name + ".wasm")
        with path.open("xb") as stream:
            stream.write(raw[:-1])
        yield path


def profile(data):
    """Count section entries after Node validates the exact bytes. No opcode scan."""
    def count(at, end):
        value = 0
        for i in range(5):
            if at >= end:
                raise ValueError("short section length")
            byte = data[at]
            value |= (byte & 127) << (i * 7)
            at += 1
            if byte < 128 and value < 2**32:
                return value, at
        raise ValueError("overlong section length")

    sections = {}
    offset = 8
    while offset < len(data):
        kind = data[offset]
        size, offset = count(offset + 1, len(data))
        end = offset + size
        if end > len(data):
            raise ValueError("truncated payload")
        if kind in (1, 3, 6, 10, 11):
            total, _ = count(offset, end)
            sections[kind] = (total, size)
        offset = end
    types, functions, globals_, code, segments = [sections[k] for k in (1, 3, 6, 10, 11)]
    if not (types[0] > 1 and functions[0] == code[0] > 1 and globals_[0] > 0):
        raise ValueError("re-evaluate the structural limit")
    return dict(types=types[0], functions=functions[0], globals=globals_[0], segments=segments[0],
                code_bytes=code[1], data_bytes=segments[1])


def run(folder, table):
    return subprocess.check_output(["node", HERE / "consumer.mjs", *images(folder)], input=table)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for both .wasm files")
    target = parser.parse_args().destination
    target.mkdir()
    for path in images(target):
        print(PINS[path.stem], path)


if __name__ == "__main__":
    main()
