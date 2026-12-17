"""Check exact public study files against the separate pre-disclosure seal."""
from __future__ import annotations

import argparse
from hashlib import sha256, file_digest
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# The same file is readable on the public study branch before the author's first case.
SEALED = "1d4120d110c644f40e890fcc9d1bc49543e27b5a1e03c81eb58ac1af5d0532fe"


def read(raw, expected=SEALED):
    if sha256(raw).hexdigest() != expected:
        raise ValueError("different commitment list")
    entries = {}
    for line in raw.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ((?:experiments|external)/[A-Za-z0-9_./-]+)", line)
        if not match:
            raise ValueError("unexpected entry")
        digest, path = match.groups()
        if path in entries or str(Path(path)) != path or ".." in Path(path).parts:
            raise ValueError("invalid path")
        entries[path] = digest
    return entries


def verify(entries, external=None):
    checked, skipped = [], []
    for key, expected in entries.items():
        if key.startswith("external/"):
            if external is None:
                skipped.append(key)
                continue
            path = external / Path(key).relative_to("external")
        else:
            path = ROOT / key
        with path.open("rb") as data:
            if file_digest(data, "sha256").hexdigest() != expected:
                raise ValueError(f"changed study input {key}")
        checked.append(key)
    return checked, skipped


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", type=Path, help="also require local copies of all external inputs")
    args = parser.parse_args()
    data = read((HERE / "COMMITMENTS.sha256").read_bytes())
    passed, missing = verify(data, args.external)
    print(f"{len(passed)} of {len(data)} commitments checked")
    if missing:
        print("External files skipped", *missing)
