"""Bind the optional codebook questions to the actual tables from check.py."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
from check import inspect, require, spelling
from project_files import Selection


def check(tables):
    questions = Selection.read(ROOT / "goals/literals/roots.json")
    by_name = {root.module: root.goal.description for root in questions.roots}
    require(set(by_name) == {"Bank", "Exact", "BitOrder", "CaseLoss"}, "different roots")
    controls = json.loads((HERE / "negative.json").read_bytes())
    measurements = json.loads((HERE / "observations.json").read_bytes())
    identity = bytes(range(256))
    orders = {"base": identity, "one": bytes(int(f"{i:08b}"[::-1], 2) for i in identity),
              "two": identity.upper()}
    codes = b"".join(spelling(i).ljust(7, b"\0") for i in identity)
    for name, variant in (("Bank", "base"), ("BitOrder", "one"), ("CaseLoss", "two"),
                          ("Exact", "base")):
        data = (tables / (variant + ".bin")).read_bytes()
        require(inspect(variant, data) == measurements[variant], "different measurement")
        obj = by_name[name]
        for key, wanted in (("records", data), ("codes", codes), ("mapping", orders[variant])):
            require(bytes.fromhex("".join(obj[key])) == wanted, f"different {name} {key}")
        mask = "ff" * 7 if name == "Exact" else controls["mask"]
        require(obj["mask"] == mask and obj["retained"] == controls["retained"], "changed filter")
        require(obj["width"] == 7 and obj["epoch"] == 811, "changed interface or epoch")
        # Full-byte question and top-three-bit question use ordinary unsigned masks.
        group = name != "Exact"
        require(obj["project"] == (224 if group else 255), "different input field")
        require(obj["answer"] == {"CaseLoss": "conflict", "Exact": 66}.get(name, 64), "answer")
        if group:
            require(int(controls["answer"][::-1], 2) << 5 == 64, "different bit order")
    print("Three observed tables and four independent codebook questions agree")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="fresh --emit directory from check.py")
    check(parser.parse_args().tables)
