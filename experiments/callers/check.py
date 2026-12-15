"""Run the pinned caller controls in a new temporary checkout from Git objects."""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = tomllib.loads((ROOT / "review/inputs.toml").read_text())["qristal"]["commit"]


def require(test, message):
    if not test:
        raise AssertionError(message)


def threshold(tmp):
    env = dict(os.environ, LEAN_PATH=str(tmp))
    source = Path("experiments/callers/Threshold.lean")
    dest = (tmp / source).with_suffix(".olean")
    dest.parent.mkdir(parents=True)
    out = subprocess.check_output(["lean", "-DautoImplicit=false", "-DwarningAsError=true",
                                   "-o", dest, source], cwd=ROOT, env=env, text=True)
    proof = [s for s in out.splitlines() if "depends on axioms" in s]
    require(len(proof) == 5 and all(s.endswith("[propext, Quot.sound]") for s in proof), out)
    subprocess.check_output(["leanchecker", "--verbose", "--fresh", "experiments.callers.Threshold"],
                            cwd=ROOT, env=env, timeout=420)
    print("Five integer threshold theorems replayed", flush=True)


def attach(tmp, name, file, marker=None):
    test = f"entalith_{name}.rs"
    src = tmp / "crates" / file
    data = src.read_text()
    if marker:
        require(data.count(marker) == 1, "test module moved")
        data = data.replace(marker, marker + f'    include!("{test}");\n')
    else:
        data += f'\n#[cfg(test)]\ninclude!("{test}");\n'
    src.write_text(data)
    src.with_name(test).write_bytes((HERE / f"{name}.rs").read_bytes())


def collect(tmp, repo):
    archive = subprocess.check_output(["git", "--no-replace-objects", "-C", repo, "archive", "--format=tar", PIN,
                                       "Cargo.toml", "Cargo.lock", "crates"])
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        files.extractall(tmp, filter="data")
    attach(tmp, "axis", "qristal-vision/src/lattice_transport/optimal_face.rs")
    attach(tmp, "chart", "qristal-vision/src/chart_atlas.rs", "mod tests {\n")
    attach(tmp, "caps", "qristal-codec/src/quotient_join/caps.rs")
    env = dict(os.environ, CARGO_TARGET_DIR=str(tmp / "target"))
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"):
        env.pop(key, None)
    data = {}
    for package in ("qristal-vision", "qristal-codec"):
        log = subprocess.check_output(["cargo", "+1.100.0", "test", "--locked", "--offline",
                                       "-p", package, "--features", "std", "--lib", "entalith_",
                                       "--", "--nocapture", "--test-threads=1", "--quiet"],
                                      cwd=tmp, env=env, text=True, timeout=420)
        for line in log.splitlines():
            key, _, body = line.lstrip(".").partition(" ")
            if key in {"RASTER", "GRID", "CODEWORDS", "CHART", "AXIS", "CAP"}:
                values = []
                while body:
                    value, end = json.JSONDecoder().raw_decode(body)
                    values.append(value)
                    body = body[end:].lstrip()
                data.setdefault(key, []).append(values)
    return data


def summarize(data):
    [[axis]] = data["AXIS"]
    result = dict(commit=PIN, queries=dict(zip(
        ["total", "at_five", "fixed", "asymmetric", "missed_zero_quota", "at_five_or_six"],
        axis, strict=True)), chart=[], caps=[])
    for index, (chart, raster, grid, code) in enumerate(zip(
            data["CHART"], data["RASTER"], data["GRID"], data["CODEWORDS"], strict=True)):
        status, complete, clipped, budget, ledger, counts, shifts, payload = chart
        expected = f"Entalith join {chr(65+index)}".encode()
        require(bytes(payload) == expected and len(grid[0]) == 841 and len(raster[0]) == 222**2,
                "unexpected chart")
        # Hash signs for portability. The Rust check compares every f32 bit
        # pattern to an independent reconstruction on the running machine.
        signs = bytes(x >> 31 for x in grid[0])
        result["chart"].append(dict(raster=sha256(bytes(raster[0])).hexdigest(),
            cells=len(signs), signs=sha256(signs).hexdigest(), payload=bytes(payload).hex(),
            codewords=bytes(code[0]).hex(), shifts=shifts, outcome=status, complete=complete,
            clipped=clipped, budget_stop=budget, ledger_stop=ledger,
            **dict(zip(["combinations", "checked", "verified", "dropped", "unverified"], counts, strict=True))))
    for key in ("raster", "signs", "codewords", "payload"):
        require(len(result["chart"]) == 2 and len({c[key] for c in result["chart"]}) == 2, key)
    for row in data["CAP"]:
        status, syntax, collision, limits, clipped, complete, budget, ledger, counts, choices, payload = row
        require(status == "Feasible", "unexpected cap outcome")
        result["caps"].append(dict(screen=syntax, collide=collision, retain=limits[0], verify=limits[1],
            clipped=clipped, complete=complete, budget_stop=budget, ledger_stop=ledger, outcome=status.lower(),
            choices=choices, payload=bytes(payload).hex() if payload else None,
            **dict(zip(["strict", "collisions", "syntax_checked", "syntax_rejected", "exact", "verified",
                        "dropped", "unverified"], counts, strict=True))))
    require(len(result["caps"]) == 6, "missing cap controls")
    return result


def main(args):
    with tempfile.TemporaryDirectory() as tmp:
        threshold(Path(tmp))
        if args.qristal:
            data = summarize(collect(Path(tmp), args.qristal.resolve()))
            if args.record:
                with args.record.open("x") as out:
                    print(json.dumps(data, indent=2), file=out)
            else:
                require(data == json.loads((HERE / "results.json").read_bytes()), "caller trace changed")
            print(data["queries"], "two chart hits, six cap controls")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qristal", type=Path, help="Git repository containing the pinned commit")
    p.add_argument("--record", type=Path)
    main(p.parse_args())
