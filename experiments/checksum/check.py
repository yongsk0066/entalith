"""Compare two data-only proofs and a lost-bit failure to a finite CRC32 experiment."""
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
KEPT = 0x9159
SEVEN_GOAL = HERE / "seven.json"
SEVEN_SOURCE = HERE / "seven.ent"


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
    identity = sha256(stream).hexdigest()
    require(identity in (HERE / "README.md").read_text(), "unpublished checksum stream")
    print(f"{len(stream)//2} records, low-16 stream SHA-256 {identity}")
    for n, matches in readings.items():
        print(f"{n} bits retained", matches)
    return bytes(stream)


def check_masks(goal, stream):
    """Classify all subsets of these 16 positions for this particular reading."""
    selected = [i for i in range(16) if KEPT >> i & 1]
    reduced = deepcopy(goal)
    for b in reduced["branches"]:
        b["equations"] = [b["equations"][i] for i in selected]
        b["rhs"] = "".join(b["rhs"][i] for i in selected)
    require(reduced == json.loads(SEVEN_GOAL.read_bytes()), "unexpected seven-bit model")
    rivals = [0] * 65536
    examples = {}
    for j, header in enumerate(b"AB"):
        first_bytes = set()
        count = 0
        for x in range(65536):
            pos = 2 * (65536 * j + x)
            delta = int.from_bytes(stream[pos:pos+2], "little") ^ TAG
            if delta & KEPT == 0:
                first_bytes.add(x & 255)
                count += 1
            if x & 128 == 0:
                rivals[delta] += 1
                if delta.bit_count() == 1:
                    record = bytes((header, x & 255, x >> 8)).hex()
                    examples.setdefault(delta.bit_length() - 1, record)
        require(count == 512 and first_bytes == set(range(128, 256)), "unexpected possibilities")
    # Each counterexample changes one retained bit and nothing else in
    # the 16-bit checksum. Removing that bit therefore defeats any subset.
    require(sorted(examples) == selected, "unexpected one-bit counterexamples")
    page = (HERE / "README.md").read_text()
    for bit, record in examples.items():
        hex_bytes = bytes.fromhex(record).hex(" ").upper()
        require(f"| {bit} | `{hex_bytes}` |" in page, f"missing counterexample for bit {bit}")
    # A missing-bit mask admits exactly those rivals whose differences are
    # subsets of it. Accumulate the counts with a subset sum transform.
    for i in range(16):
        bit = 1 << i
        for missing in range(65536):
            if missing & bit:
                rivals[missing] += rivals[missing ^ bit]
    # A full-reading witness satisfies every subset, so existence is fixed.
    for missing, count in enumerate(rivals):
        require((count == 0) == (missing & KEPT == 0), f"mask {missing:#x}")
    require(rivals.count(0) == 512, "unexpected number of sufficient masks")
    print(f"{rivals.count(0)} of 65536 masks force bit 7, minimum mask {KEPT:#06x}")
    print("Single-bit counterexamples", sorted(examples.items()))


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
    seven = cli(directory, 0, "verify", SEVEN_SOURCE, "--expect", SEVEN_GOAL)
    require(seven["approved"] and seven["status"] == "ACCEPTED", "seven-bit proof failed")
    print("7 selected bits", seven["status"], "1024 compatible records")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--go", action="store_true", help="also compare the Go standard library")
    args = parser.parse_args()
    model = json.loads(GOAL.read_bytes())
    stream = enumerate_records(model)
    check_masks(model, stream)
    if args.go:
        env = dict(os.environ, GOWORK="off", GOPROXY="off", GOTOOLCHAIN="local")
        other = subprocess.check_output(["go", "run", "oracle.go"], cwd=HERE, env=env, timeout=180)
        require(other == stream, "Go differs from the measured CRC32 stream")
        print("Go stream identical")
    with tempfile.TemporaryDirectory(prefix="crc-study-") as tmp:
        replay(Path(tmp), model)


if __name__ == "__main__":
    main()
