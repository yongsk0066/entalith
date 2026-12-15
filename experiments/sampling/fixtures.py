"""Public inputs shared by the fresh CLI, editor and replay controls."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONTRACTS = ROOT / "contracts/sampling"
GOALS = ROOT / "goals/sampling"

# Name, independent goal, expected status, length of the checked prefix.
CASES = (
    ("paused", "reader", "OPEN", 3),
    ("refuted", "refuted", "REJECTED", 3),
    ("complete", "reader", "ACCEPTED", 4),
    ("early", "reader", "ACCEPTED", 4),
    ("direct", "reader", "ACCEPTED", 2),
    ("conflict", "wide", "ACCEPTED", 4),
    ("empty", "empty", "ACCEPTED", 4),
    ("loose", "loose", "OPEN", 3),
    ("directed", "loose", "ACCEPTED", 4),
    ("stale", "wide", "REJECTED", 1),
)


def image() -> bytes:
    # Remove the high length marker from the reference. Independently
    # compare a fresh build to these bytes in the engine study.
    word, = re.findall(r"^  0x1([0-9a-f]+)", (HERE / "Reference.lean").read_text(), re.M)
    return bytes.fromhex(word)[::-1]


def source(name):
    return (CONTRACTS / f"{name}.ent").read_text(encoding="ascii")


if __name__ == "__main__":
    import argparse
    from hashlib import sha256
    import json

    p = argparse.ArgumentParser(description="Extract the example bytes without running a compiler.")
    p.add_argument("output", type=Path, help="new file for pair_mean.wasm")
    args = p.parse_args()
    program = image()
    expected = json.loads((GOALS / "reader.json").read_bytes())["image_sha256"]
    if sha256(program).hexdigest() != expected:
        raise ValueError("example differs from the selected reader digest")
    with args.output.open("xb") as f:
        f.write(program)
    print(expected)
