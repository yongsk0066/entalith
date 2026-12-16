"""Rebuild the real program, compare its finite observation filter and retain refusals."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools"), str(HERE.parent), str(HERE)]
import components
from goals import Goal
from observation_oracle import worlds
from records import CASES, read

TARGET = "wasm32-unknown-unknown"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def spelling(key):
    escapes = {0: rb"\0", 9: rb"\t", 10: rb"\n", 13: rb"\r", 39: rb"\'", 92: rb"\\"}
    if key in escapes:
        body = escapes[key]
    elif 32 <= key <= 126:
        body = bytes([key])
    else:
        body = f"\\x{key:02X}".encode("ascii")
    return b"b'" + body + b"'"


def inspect(case, data):
    require(len(data) == 2048, "wrong byte count")
    rows = [data[i:i+8] for i in range(0, len(data), 8)]
    control = json.loads((HERE / "negative.json").read_bytes())
    mask, bits = [bytes.fromhex(control[k]) for k in ("mask", "retained")]
    goal = Goal.from_file((HERE / case / "goal.json").read_bytes()).description
    branch, = goal["branches"]
    predicted = {int(word[::-1], 2): out for word, _, out in worlds(branch)}
    require(branch["inputs"] == 8 and goal["answer"] == control["answer"], "question changed")

    def info(i):
        token = rows[i][1:].rstrip(b"\0").decode("ascii")
        return dict(input=i, value=rows[i][0], token=token, bank=f"{i >> 5:03b}"[::-1])

    matches = []
    for i, row in enumerate(rows):
        key = {"base": i, "one": int(f"{i:08b}"[::-1], 2), "two": bytes([i]).upper()[0]}[case]
        require(row == bytes([key]) + spelling(key).ljust(7, b"\0"), f"wrong record at {i}")
        keep = bytes(x & y for x, y in zip(row[1:], mask, strict=True)) == bits
        require(keep == (i in predicted), f"different filter at {i}")
        if keep:
            item = info(i)
            require(item["bank"] == predicted[i], "wrong public projection")
            matches.append(item)
    require(control["input"] not in predicted, "negative control fits")
    return dict(sha256=sha(data), records=len(rows), values=len({r[0] for r in rows}),
                tokens=len({r[1:] for r in rows}), matches=matches, negative=info(control["input"]),
                lengths=Counter(str(len(r[1:].rstrip(b"\0"))) for r in rows))


def deny(folder, image, data):
    packet = folder / "unsupported.vproof"
    question = folder / "trace.json"
    source = folder / "invoke.ent"
    # Keep the same export and ABI, with actual byte and token returns from this build.
    events = [["call", 10, slot, value] for slot, value in enumerate(data[80:88])]
    lines = "".join(f"  call {x} {y} returns {z};\n" for _, x, y, z in events)
    source.write_text("module Literal;\nimport wasm;\n"
                      "contract read = invoke literal abi i32_i32_to_i32 build syn;\n"
                      "trace sample {\n" + lines + "}\n"
                      "claim seen using execute(sample);\nconclude seen;\n")
    question.write_text(json.dumps(dict(format="entalith.wasm/1", export="literal",
                                         abi="i32_i32_to_i32", build="syn",
                                         image_sha256=sha(image.read_bytes()), events=events)) + "\n")
    result = subprocess.run([ROOT / "bin/entalith", "verify", source, "--expect", question,
                             "--artifact", image, "--bundle", packet], capture_output=True, text=True)
    require(result.returncode == 3 and "artifact exceeds 16384 bytes" in result.stderr,
            f"unexpected invocation result {result}")
    require(not packet.exists(), "issued a packet for an unsupported module")


def build(folder, case):
    for name in ("Cargo.toml", "Cargo.lock", "lib.rs", "probe.rs"):
        shutil.copyfile(HERE / name, folder / name)
    shutil.copyfile(HERE / case / "emit.rs", folder / "emit.rs")
    env = os.environ.copy()
    home = Path(env.get("CARGO_HOME", Path.home() / ".cargo")).resolve()
    # Normalize dependency source paths in panic messages in this extra Wasm build.
    env.update(CARGO_HOME=str(home), CARGO_TARGET_DIR=str(folder / "target"))
    opts = ["--release", "--offline", "--locked"]
    cargo = ["cargo", "+1.100.0"]
    program = [*cargo, "run", *opts, "--bin", "probe"]
    data = subprocess.check_output(program, cwd=folder, env=env)
    facts = inspect(case, data)
    env["CARGO_ENCODED_RUSTFLAGS"] = f"--remap-path-prefix={home}=/cargo"
    subprocess.run([*cargo, "build", *opts, "--lib", "--target", TARGET],
                   cwd=folder, env=env, check=True)
    image = folder / "target" / TARGET / "release/literal_study.wasm"
    raw = image.read_bytes()
    slots = subprocess.check_output(["node", HERE / "run.mjs", image])
    require(data == slots, "Wasm disagreement")
    selected = components.run(folder, slots)
    require(selected == bytes(m["input"] for m in facts["matches"]), "component selection differs")
    print(case, components.profile(raw), "component-selected", list(selected))
    deny(folder, image, data)
    print(case, len(raw), sha(raw), "2048 returns match, execution profile refused")
    return data, facts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", type=Path, help="keep the raw observed tables in a new directory")
    args = parser.parse_args()
    pins = tomllib.loads((HERE / "Cargo.lock").read_text())["package"]
    crate, = [p for p in pins if p["name"] == "syn"]
    study = json.loads((HERE.parent / "screening.json").read_bytes())
    require(crate["version"] == study["decisions"][0]["version"] and
            crate["checksum"] == study["selection"]["sha256"], "different selected package")
    tables, original = read("registry")
    captures = {}
    for case in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            data, facts = build(Path(tmp), case)
        require(data == tables[case] and facts == original[case], f"changed observations for {case}")
        captures[case] = data
    if args.emit:
        args.emit.mkdir()
        for case, data in captures.items():
            (args.emit / (case + ".bin")).write_bytes(data)
    print("768 records, three exact filters, three negative controls and three refusals")


if __name__ == "__main__":
    main()
