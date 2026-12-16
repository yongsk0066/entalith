"""Run the pinned caller controls in a new temporary checkout from Git objects."""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = tomllib.loads((ROOT / "review/inputs.toml").read_text())["qristal"]["commit"]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
import receipt
from replay import Review, Workspace, call, installation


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


def attach(tmp, name, file, marker=None, before=None):
    test = f"entalith_{name}.rs"
    src = tmp / "crates" / file
    data = src.read_text()
    if before:
        require(data.count(before) == 1, "probe site moved")
        data = data.replace(before, f'    #[cfg(test)]\n    include!("{test}");\n' + before)
    elif marker:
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
    chart = "qristal-vision/src/chart_atlas.rs"
    axis = "qristal-vision/src/lattice_transport/optimal_face.rs"
    attach(tmp, "axis", axis)
    attach(tmp, "chart", chart, "mod tests {\n")
    attach(tmp, "seam", chart, "mod tests {\n")
    attach(tmp, "selection", chart, before="        let mut low_slack_mask = vec![0u8; n * n];")
    attach(tmp, "first", axis, before="            if i >= n\n")
    attach(tmp, "second", axis, before="            for (from, to, dir) in [(i, j, 0), (j, i, 1)] {")
    attach(tmp, "inserted", axis, before="                        outgoing[from] = outgoing[from].saturating_add(cap);")
    attach(tmp, "network", axis, before="            let mut tested = vec![false; k];")
    attach(tmp, "intersection", axis, before="        Some(u.into_iter().zip(v).map(|(a, b)| a && b).collect())")
    attach(tmp, "caps", "qristal-codec/src/quotient_join/caps.rs")
    attach(tmp, "selected", chart, before="            use qristal_codec::JoinStatus;")
    attach(tmp, "table", "qristal-codec/src/quotient_join/caps.rs", before="    (report, hit, expected)")
    env = dict(os.environ, CARGO_TARGET_DIR=str(tmp / "target"))
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"):
        env.pop(key, None)
    data, builds = {}, {}
    for package in ("qristal-vision", "qristal-codec"):
        args = ["cargo", "+1.100.0", "test", "--locked", "--offline", "-p", package,
                "--features", "std", "--lib", "--no-run", "--message-format=json"]
        artifacts = subprocess.check_output(args, cwd=tmp, env=env, text=True, timeout=420)
        objects = [json.loads(s) for s in artifacts.splitlines()]
        for obj in objects:
            if obj.get("reason") == "compiler-message":
                print(obj["message"].get("rendered", ""), file=sys.stderr)
        [binary] = [Path(rec["executable"]) for rec in objects if rec.get("executable")
                    and rec["target"]["name"] == package.replace("-", "_") and rec["profile"]["test"]]
        require(binary.resolve().is_relative_to(tmp.resolve() / "target"), "unexpected test path")
        builds[package] = sha256(binary.read_bytes()).hexdigest()
        log = subprocess.check_output([binary, "entalith_", "--nocapture", "--test-threads=1", "--quiet"],
                                      cwd=tmp / "crates" / package, env=env, text=True, timeout=420)
        require(sha256(binary.read_bytes()).hexdigest() == builds[package], "executable changed")
        for line in log.splitlines():
            key, _, body = line.lstrip(".").partition(" ")
            if key in {"RASTER", "GRID", "CODEWORDS", "CHART", "AXIS", "CAP", "PINNED", "ARCS",
                       "SEAM", "CORNERS", "AXES", "NETWORK", "INSERTED", "FORWARD", "REVERSE",
                       "OPTIONS", "JOININPUT", "SHIFT", "JOINCHOICE", "RETURN", "TABLE", "LATE"}:
                values = []
                while body:
                    value, end = json.JSONDecoder().raw_decode(body)
                    values.append(value)
                    body = body[end:].lstrip()
                data.setdefault(key, []).append(values)
    return data, builds


def prove(tmp, repo, review, records):
    imports = tmp / "inputs"
    imports.mkdir()
    (imports / "GraphFace.lean").write_bytes(review.upstream(repo, "GraphFace"))
    folder = tmp / "modules"
    folder.mkdir()
    ws = Workspace(review, folder, installed=installation(None, review), approved_imports=imports)
    ws.stage("adapters.qristal.FlowCertificate")
    ws.stage("audit.Kernel")
    base = Path("experiments/callers")
    (folder / base).mkdir(parents=True)
    flags = ["-DautoImplicit=false", "-DwarningAsError=true"]
    for name in ("Audit", "Directed", "Pinned", "Reduction", "Seam", "SeamTrace", "Words", "Chart", "ChartInput", "Clipped"):
        source = base / f"{name}.lean"
        (folder / source).write_bytes((ROOT / source).read_bytes())
        call([ws.lean, *flags, "-o", source.with_suffix(".olean"), source], folder, ws.env)

    def run(driver, record):
        path = base / f"{driver}.lean"
        (folder / path).write_bytes((ROOT / path).read_bytes())
        case = tmp / f"{driver}.json"
        case.write_text(json.dumps(record, separators=(",", ":")))
        return json.loads(call([ws.lean, *flags, "--run", path, case], folder, ws.env, timeout=420))

    address, joins = records
    first = run("AddressMain", address)
    second = run("JoinMain", joins)
    require(first["changed"] == 96 and first["seams"]["changed"] == 5960
            and second["chartChanges"] == 24 and second["swaps"] == 2 and second["suffixes"] == 2
            and second["capChanges"] == 6 and second["coordinated"] == 6
            and second["capChecks"] == 8 and second["wordChecks"] == 9, "missing controls")
    require(first["axioms"] == first["seams"]["axioms"] == second["axioms"] == ["propext", "Quot.sound"],
            "unexpected assumptions")
    return dict(review=review.identity, study=sha256(receipt.encode(receipt.experiment())).hexdigest(),
                address=address["rows"], seams_sha256=sha256(receipt.encode(address["seams"])).hexdigest(),
                joins_sha256=receipt.portable(records),
                kernel=dict(address=first, joins=second))


def summarize(data):
    [[axis]] = data["AXIS"]
    result = dict(commit=PIN, queries=dict(zip(
        ["total", "at_five", "fixed", "asymmetric", "missed_zero_quota", "at_five_or_six"],
        axis, strict=True)), chart=[], caps=[])
    result["seams"] = []
    for i, rows in enumerate(receipt.seams(data)):
        masks = data["AXES"][i][1:]
        combined = data["CORNERS"][i][-1]
        result["seams"].append(dict(values=sum(map(len, rows)), pinned=[sum(m) for m in [*masks, combined]],
                                    kept=[len(data["NETWORK"][j][-1]) for j in (2*i, 2*i+1)],
                                    erasures=rows[-1], digest=sha256(receipt.encode(rows)).hexdigest()))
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
        directory = Path(tmp)
        if args.replay:
            review = Review.load()
            records = receipt.read(args.replay, review, args.expect)
            result = prove(directory, args.qristal.resolve(), review, records)
            published = json.loads((HERE / "results.json").read_bytes())
            require(all(value == published[k] for k, value in result.items()), "different caller receipt")
            print("Both captures replayed under the selected review", args.expect)
            return
        threshold(directory)
        if args.qristal:
            review = Review.load()
            repo = args.qristal.resolve()
            traces, builds = collect(directory, repo)
            data = summarize(traces)
            records = receipt.inputs(traces, PIN, builds)
            data.update(prove(directory, repo, review, records))
            if args.record:
                with args.record.open("x") as out:
                    print(json.dumps(data, indent=2), file=out)
            else:
                require(data == json.loads((HERE / "results.json").read_bytes()), "caller trace changed")
            print(data["queries"], "three seam calls, two chart hits, six cap controls")
            if args.capture:
                print("Caller manifest SHA-256", receipt.write(args.capture, review, records, builds))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qristal", type=Path, help="Git repository containing the pinned commit")
    p.add_argument("--record", type=Path)
    p.add_argument("--capture", type=Path, help="save both host-specific numeric inputs in a new directory")
    p.add_argument("--replay", type=Path, help="recheck a numeric capture without building Rust")
    p.add_argument("--expect", help="independently supplied capture manifest SHA-256")
    args = p.parse_args()
    if (args.replay or args.record or args.capture) and not args.qristal:
        p.error("caller studies require --qristal with the pinned commit")
    if bool(args.replay) != bool(args.expect) or (args.replay and (args.record or args.capture)):
        p.error("use --replay and --expect together without --record or --capture")
    main(args)
