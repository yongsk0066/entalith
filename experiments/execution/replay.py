"""Compare prefix reuse, staged modules and independent kernel replay after edits."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / folder) for folder in ("tools", "tests", "experiments/wasm")]
from contract_cases import cases, image_bytes
from evidence import Packet, pack, run
from goals import canonical
from images import neighbor
from replay import Review, ReviewError, Workspace, call

# Baseline, submission, proposed prefix length, expected execution route.
# The same edit appears twice when we propose both safe and stale prefixes.
EDITS = [
    ("neighbor", "neighbor", 9, "resume"),
    ("neighbor", "relabeled", 2, "clean"),
    ("neighbor", "wasm-build", 2, "input"),
    ("neighbor", "wasm-abi", 2, "input"),
    ("neighbor", "wasm-data", 2, "clean"),
    ("neighbor", "wasm-new-byte", 2, "clean"),
    ("neighbor", "wasm-unsupported", 2, "clean"),
    ("neighbor", "wasm-rollback", 3, "resume"),
    ("neighbor", "wasm-rollback", 4, "clean"),
    ("session", "session", 7, "resume"),
    ("session", "wasm-table", 7, "resume"),
    ("session", "wasm-table", 8, "clean"),
    ("session", "wasm-actual", 7, "resume"),
    ("session", "wasm-actual", 8, "clean"),
]


def reports(ws, items, names):
    order = list(dict.fromkeys(names))
    results = run(ws, [items[k].submission for k in order])
    for name, report in zip(order, results, strict=True):
        if report["code"] != items[name].code or items[name].submission.check:
            raise ValueError(f"unexpected verdict for {name}")
    return dict(zip(order, results, strict=True))


def compare(review, prefix, first, second):
    matrix = cases(review, False, image_bytes(review), neighbor())
    items = {row.name: row for row in matrix}
    warm = Workspace(review, first, installed=prefix)
    original = reports(warm, items, (k for k, *_ in EDITS))
    changed = [k for _, k, *_ in EDITS]
    reused = reports(warm, items, changed)

    # This directory has no compiled inputs and receives no earlier edits.
    cold = Workspace(review, second, installed=prefix)
    clean = reports(cold, items, changed)
    if canonical(reused) != canonical(clean):
        raise ValueError("different reports after restaging")
    for k, result in clean.items():
        item = items[k].submission
        if result["approved"] and pack(item, reused[k]) != pack(item, result):
            raise ValueError(f"different bundle for {k}")

    # Independently exercise actual state reuse, including a request to reuse
    # a prefix whose final instruction has changed since the previous run.
    warm.stage("library.wasm.Resume")
    payload = [{"original": items[before].submission.request(review),
                "changed": items[after].submission.request(review), "keep": keep}
               for before, after, keep, _ in EDITS]
    (first / "edits.json").write_bytes(canonical(payload))
    (first / "Resume.lean").write_bytes((HERE / "Resume.lean").read_bytes())
    lines = call([warm.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                  "Resume.lean", "edits.json"], first, warm.env).splitlines()
    rows = []
    for (base, edit, keep, route), line in zip(EDITS, lines, strict=True):
        probe = json.loads(line)
        result = clean[edit]
        full = probe.pop("fresh")
        incremental = probe.pop("incremental")
        if full - incremental != (keep if route == "resume" else 0):
            raise ValueError(f"wrong event count for {edit} at {keep}")
        if probe != {"ok": result["approved"], "path": route}:
            raise ValueError(f"prefix mismatch for {edit} at {keep}")
        item = items[edit].submission
        old = pack(items[base].submission, original[base])
        try:
            packet = Packet.read(review, item.goal, old, source=item.source, artifact=item.artifact)
        except ReviewError:
            bound = False
        else:
            bound = packet.compare(result)["approved"]
        if bound != (base == edit):
            raise ValueError(f"stale or missing approval for {edit}")
        rows.append({"from": base, "to": edit, "proposed_events": keep, "route": route,
                     "fresh_events": full, "incremental_events": incremental,
                     "verdict": result["status"], "original_packet_matches": bound})
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="compare the stored decisions")
    args = p.parse_args()
    review = Review.load()
    prefix = Path(call(["lean", "--print-prefix"], ROOT).decode().strip())
    with TemporaryDirectory() as a, TemporaryDirectory() as b:
        results = compare(review, prefix, Path(a), Path(b))
    if args.check:
        if results != json.loads((HERE / "edits.json").read_bytes()):
            raise ValueError("execution edit results changed")
        print(f"{len(results)} checkpoint proposals agreed with clean replay")
    else:
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
