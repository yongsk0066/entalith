"""Measure warm full replacements and navigation over the public stdio interface."""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
import re
import sys
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from lsp_client import Wire


def measure(wire, folder, fixture, size, repetitions):
    samples = defaultdict(list)
    text = (ROOT / "contracts" / (fixture + ".ent")).read_text()
    old, new = ("Reader", "Sample") if fixture == "paused" else ("Recovery", "FixtureA")
    if size > len(text):
        # Add only blank lines. Keep the number of declarations fixed.
        full, rest = divmod(size - len(text), 512)
        text += (" " * 511 + "\n") * full + " " * rest
    if len(text.encode()) != size or not text.startswith("module " + old + ";"):
        raise AssertionError("fixture changed")
    changes = (text, text.replace("module " + old, "module " + new, 1))
    uri = (folder / f"{fixture}-{size}.ent").as_uri()
    params = {"textDocument": {"uri": uri}}
    prefix = "textDocument/"
    doc = dict(uri=uri, languageId="entalith", text=text, version=0)
    wire.notify(prefix + "didOpen", {"textDocument": doc})
    wire.call(prefix + "documentSymbol", params)

    def elapsed(key, start):
        samples[key].append(round((perf_counter_ns() - start) / 1000))

    for i in range(1, repetitions + 1):
        wire.log.clear()
        start = perf_counter_ns()
        wire.notify(prefix + "didChange", {"textDocument": dict(uri=uri, version=i),
                                          "contentChanges": [{"text": changes[i % 2]}]})
        names = wire.call(prefix + "documentSymbol", params)
        elapsed("edit_and_symbols", start)
        latest = next(m["params"] for m in reversed(wire.log)
                      if m["method"] == prefix + "publishDiagnostics")
        if latest["version"] != i or latest["uri"] != uri:
            raise AssertionError("obsolete diagnostics")
        issues = [d["message"] for d in latest["diagnostics"]]
        if size > 16384:
            if names or len(issues) != 1 or "16384" not in issues[0]:
                raise AssertionError("size limit did not apply")
            continue
        if names[0]["name"] != (new if i % 2 else old):
            raise AssertionError("wrong module after replacement")
        if fixture == "paused":
            if len(issues) != 1 or "join.branchB requires Reader.Right" not in issues[0]:
                raise AssertionError("missing diagnosis")
            continue
        if issues:
            raise AssertionError(issues)
        point = dict(params, position={"line": 36, "character": 21})
        for query in ("documentSymbol", "hover", "definition", "completion"):
            start = perf_counter_ns()
            answer = wire.call(prefix + query, params if query == "documentSymbol" else point)
            elapsed(query, start)
            if query == "documentSymbol" and answer != names:
                raise AssertionError("different symbol table")
            if query == "hover" and "Raw east = 11" not in answer["contents"]["value"]:
                raise AssertionError("unexpected hover")
            if query == "definition" and answer["range"]["start"]["line"] != 28:
                raise AssertionError("wrong certificate")
            if query == "completion" and "r" not in {item["label"] for item in answer}:
                raise AssertionError("no certificate completion")
    wire.notify(prefix + "didClose", params)
    return samples


def save(output, records):
    data = {"unit": "us", "review": sha256((ROOT / "review/inputs.toml").read_bytes()).hexdigest(),
            "python": platform.python_version(), "os": platform.system(), "architecture": platform.machine()}
    # Compact only the arrays of integer microseconds.
    data["samples"] = records
    raw = re.sub(r"\[[\d,\s]+\]", lambda a: json.dumps(json.loads(a[0])), json.dumps(data, indent=2))
    with output.open("x") as file:
        file.write(raw + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="new raw sample file, microseconds")
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--starts", type=int, default=5)
    p.add_argument("--repetitions", type=int, default=100)
    args = p.parse_args()
    if min(args.starts, args.repetitions) < 1 or args.output.exists():
        p.error("use positive sample counts and a new output path")
    groups = (("paused", 324), ("recovery", 816), ("recovery", 16384), ("recovery", 16385))
    records = []
    for _ in range(args.starts):
        with tempfile.TemporaryDirectory() as path:
            wire = Wire(path, "--prepared", args.prepared.resolve())
            try:
                wire.call("initialize", {"capabilities": {}})
                wire.notify("initialized", {})
                records.append({str(n): measure(wire, Path(path), name, n, args.repetitions)
                                for name, n in groups})
            finally:
                wire.stop()
    save(args.output, records)
    print("bytes operation samples p50_us p95_us max_us")
    for size in records[0]:
        for key in records[0][size]:
            xs = sorted(x for record in records for x in record[size][key])
            print(size, key, len(xs), xs[ceil(len(xs)*.5)-1], xs[ceil(len(xs)*.95)-1], xs[-1])


if __name__ == "__main__":
    main()
