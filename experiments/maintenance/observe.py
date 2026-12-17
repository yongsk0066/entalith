"""Rebuild a reviewed study program and compare its entire declared input space."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def require(ok, why):
    if not ok:
        raise ValueError(why)


def apply(matrix, offset, word):
    return "".join(str((int(b) + sum(int(s) * int(t) for s, t in zip(row, word, strict=True))) % 2)
                   for row, b in zip(matrix, offset, strict=True))


def compare(info, table, branch):
    join = info["domain"] == "join"
    width, stride = (12, 2) if join else (8, 8)
    require(len(table) == stride << width and branch["inputs"] == width, "input domain")
    if not join:
        mask, kept = (bytes.fromhex(info[k]) for k in ("mask", "retained"))
    count = 0
    for i in range(1 << width):
        row = table[stride*i:stride*(i+1)]
        if join:
            fits = row == bytes.fromhex(info["record"])
        else:
            fits = bytes(x & y for x, y in zip(row[1:], mask, strict=True)) == kept
        word = format(i, f"0{width}b")[::-1]
        rhs = branch["rhs"]
        feasible = apply(branch["equations"], "0" * len(rhs), word) == rhs
        require(feasible == fits, f"filter at {i}")
        require(i != info["input"] or fits, "selected input missing")
        require(i != info["negative"] or not fits, "negative input matched")
        projected = apply(branch["project"], branch["offset"], word)
        public = apply(branch["observe"], branch["bias"], projected)
        require(public == (word[:4] if join else word[5:]), f"reading at {i}")
        count += fits
    return dict(rows=1 << width, matches=count, bytes=len(table), table=sha256(table).hexdigest())


def measure(question, work, materials):
    def load(path):
        return json.loads(path.read_bytes())

    def install(src):
        require(not src.is_symlink() and src.is_file(), src.name)
        shutil.copyfile(src, work / src.name)

    def run(*args, data=b"", **opts):
        return subprocess.run(args, input=data, cwd=work, stdout=subprocess.PIPE, check=True,
                              timeout=240, **opts).stdout

    info = load(question / "input.json")
    goal = load(question / "goal.json")
    branch, = goal["branches"]
    domain = info["domain"]
    require(domain in ("join", "literal"), "domain")
    install(materials / "probe.rs")
    if domain == "join":
        install(question / "store.rs")
        run("rustc", "+1.100.0", "--edition=2021", "-Dwarnings", "probe.rs")
        binary = work / "probe"
        capture = info["capture"]
        require(capture in ("captured", "negative"), "chart")
        for name in ("captured", "negative"):
            good = name == capture
            chart = load(materials / (name + ".json"))["chart"]
            words = bytes.fromhex(chart["codewords"])
            require(len(words) == 44 and words[16] >> 4 == bytes.fromhex(chart["payload"])[-1] & 15,
                    "chart layout")
            index = sum((words[k] >> 4) << (4*j) for j, k in enumerate((16, 13, 14)))
            require(index == info["input" if good else "negative"], "chart assignment")
            rows = run(binary, data=words)
            record = info["record" if good else "negative_record"]
            require(rows[:2] == rows[2+index*2:4+index*2] == bytes.fromhex(record), "chart return")
            if name == "captured":
                table = rows[2:]
            else:
                require(rows[2:] == table, "chart background")
    else:
        install(question / "emit.rs")
        for name in ("lib.rs", "Cargo.lock", "Cargo.toml"):
            install(materials / name)
        binary = work / "target/release/probe"
        table = run("cargo", "+1.100.0", "run", "--release", "--offline", "--locked", "--bin", "probe",
                    env=dict(os.environ, CARGO_TARGET_DIR=str(work / "target")))
    return dict(**compare(info, table, branch), program=sha256(binary.read_bytes()).hexdigest(),
                question=sha256((question / "goal.json").read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", type=Path)
    parser.add_argument("--materials", type=Path, required=True, help="reviewed shared files")
    parser.add_argument("--log", type=Path, required=True, help="new private JSON file")
    args = parser.parse_args()
    with args.log.open("x") as out:
        t = time.monotonic_ns()
        record = dict(start=datetime.now(timezone.utc).isoformat(timespec="milliseconds"), success=False)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                record.update(measure(args.question, Path(tmp), args.materials))
            record.update(success=True)
        finally:
            record.update(elapsed_ms=round((time.monotonic_ns()-t)/1e6))
            print(json.dumps(record, sort_keys=True), file=out)
        print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    main()
