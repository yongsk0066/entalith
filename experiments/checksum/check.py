"""Check one data-only contract against a finite CRC32 experiment and a lost bit."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parents[1] / "bin/entalith"
SOURCE = HERE / "record.ent"
GOAL = HERE / "record.json"
TAG = 0xEE1F


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def enumerate_records(goal):
    """Read masks directly from the public file. Never consult a proof."""
    headers = [b["id"] for b in goal["branches"]]
    require(headers == list(b"AB") and goal["answer"] == "1", "review the expected record")
    stream = bytearray()
    readings = {16: [], 15: []}
    for b in goal["branches"]:
        rows = [int(row[::-1], 2) for row in b["equations"]]
        constant = TAG ^ int(b["rhs"][::-1], 2)
        required = [f"{1<<i:016b}"[::-1] for i in range(8)]
        require(len(rows) == 16 and b["inputs"] == 16, "wrong input shape")
        require(b["project"] == required and b["offset"] == "00000000"
                and b["observe"] == ["00000001"] and b["bias"] == "0", "wrong observation")
        for x in range(65536):
            body = bytes((b["id"], x & 255, x >> 8))
            actual = zlib.crc32(body) & 0xFFFF
            stream.extend(actual.to_bytes(2, "little"))
            linear = sum(((row & x).bit_count() % 2) << i for i, row in enumerate(rows))
            require(actual == (linear ^ constant), body.hex())
            for n, matches in readings.items():
                if (actual ^ TAG) & ((1 << n) - 1) == 0:
                    matches.append((body.hex(), (body[1] >> 7) & 1))
    require(readings[16] == [("41a518", 1), ("41c4c0", 1)], "unexpected full observations")
    require(readings[15] == readings[16] + [("422912", 0), ("4248ca", 0)], "unexpected rivals")
    print(f"{len(stream)//2} records, low-16 stream SHA-256 {sha256(stream).hexdigest()}")
    for n, matches in readings.items():
        print(f"{n} bits retained", matches)
    return bytes(stream)


def lose_bit(goal, source):
    """Drop the final equation and its column of evidence in each branch."""
    changed = deepcopy(goal)
    for b in changed["branches"]:
        b["equations"].pop()
        b["rhs"] = b["rhs"][:-1]
    out = []
    count = 0
    for line in source.splitlines():
        if line.startswith("branch "):
            count = 0
        if line.strip().startswith("equation "):
            count += 1
            if count == 16:
                continue
        if line.strip().startswith("mix "):
            row = line.split()[1].removesuffix(";")
            require(len(row) == 16, "expected one bit per equation")
            line = f"  mix {row[:-1]};"
        out.append(line)
    return changed, "\n".join(out) + "\n"


def cli(directory, code, *args):
    result = subprocess.run([sys.executable, "-ISB", DRIVER, *args, "--json"],
                            capture_output=True, stdin=subprocess.DEVNULL, cwd=directory, timeout=300)
    require(result.returncode == code, (result.stdout + result.stderr).decode()[-600:])
    return json.loads(result.stdout)


def replay(directory, goal):
    target, source = lose_bit(goal, SOURCE.read_text())
    (directory / "less.json").write_text(json.dumps(target))
    (directory / "less.ent").write_text(source)
    valid = cli(directory, 0, "verify", SOURCE, "--expect", GOAL, "--bundle", "record.vproof")
    audited = cli(directory, 0, "audit", "record.vproof", "--expect", GOAL, "--source", SOURCE)
    require(valid["approved"] and valid["status"] == "ACCEPTED"
            and audited["approved"] and audited["status"] == "AUDITED"
            and valid["bundle_sha256"] == audited["bundle_sha256"], "approval mismatch")
    stale = cli(directory, 1, "audit", "record.vproof", "--expect", "less.json")
    require(not stale["approved"] and "independent goal" in stale["reason"], "accepted stale goal")
    old, edited = cli(directory, 1, "verify", SOURCE, "less.ent", "--expect", "less.json")
    require(all(r["status"] == "REJECTED" and not r["approved"] for r in (old, edited)), "false approval")
    require("row count differs" in old["reason"], old["reason"])
    require("must derive 0 = 1" in edited["reason"] and edited["checked"] == valid["checked"][:1],
            edited["reason"])
    print(f"16 bits {valid['status']} and {audited['status']}, 15 bits {edited['status']}")
    print(edited["reason"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--go", action="store_true", help="also compare the Go standard library")
    args = parser.parse_args()
    model = json.loads(GOAL.read_bytes())
    stream = enumerate_records(model)
    if args.go:
        env = dict(os.environ, GOWORK="off", GOPROXY="off", GOTOOLCHAIN="local")
        other = subprocess.check_output(["go", "run", "oracle.go"], cwd=HERE, env=env, timeout=180)
        require(other == stream, "Go differs from the measured CRC32 stream")
        print("Go stream identical")
    with tempfile.TemporaryDirectory(prefix="crc-study-") as tmp:
        replay(Path(tmp), model)


if __name__ == "__main__":
    main()
