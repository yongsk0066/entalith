"""Repeat one Neovim and one VS Code session per pair. Keep paths and logs local."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EDITORS = ("neovim", "vscode")


def run(editor, number, args):
    home = args.work / f"{number}-{editor}"
    with home.with_suffix(".log").open("x") as out:
        subprocess.run([sys.executable, "-B", HERE / "run.py", editor, home,
                        "--prepared", args.prepared, "--reference", args.reference],
                       stdout=out, stderr=subprocess.STDOUT, check=True)
    return json.loads((home / "results.json").read_bytes())


def combine(pairs):
    shared = {}
    methods = {}
    samples = {}
    for pair in pairs:
        for editor, row in zip(EDITORS, pair, strict=True):
            if row["editor"] != editor or row["stale_approvals"] != 0:
                raise ValueError("wrong editor or stale approval")
            fixed = {k: row[k] for k in ("review", "locations", "outcomes", "late",
                                         "identical_reports", "stale_approvals", "reader_bundle")}
            if shared and fixed != shared:
                raise ValueError("different results across sessions")
            shared = fixed
            client = {k: row[k] for k in ("version", "highlight")}
            if methods.setdefault(editor, client) != client:
                raise ValueError("different clients during measurement")
            series = samples.setdefault(editor, {})
            if series and row["durations_ms"].keys() != series.keys():
                raise ValueError("incomplete measurements")
            for name, value in row["durations_ms"].items():
                series.setdefault(name, []).append(value)
    return {"pairs": len(pairs), "os": platform.system(), "architecture": platform.machine(),
            "python": platform.python_version(), "clients": methods, "per_session": shared,
            "durations_ms": samples}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--pairs", type=int, default=5)
    args = p.parse_args()
    if args.pairs < 1:
        p.error("at least one pair is required")
    args.work.mkdir()
    pairs = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(args.pairs):
            jobs = [pool.submit(run, editor, i+1, args) for editor in EDITORS]
            pairs.append([job.result() for job in jobs])
            print(f"Completed pair {i+1} of {args.pairs}", flush=True)
    result = combine(pairs)
    (args.work / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    for editor, series in result["durations_ms"].items():
        print(editor, "medians in ms", {k: median(v) for k, v in series.items()})


if __name__ == "__main__":
    main()
