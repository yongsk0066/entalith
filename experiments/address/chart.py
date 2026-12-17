"""Project one independently identified chart capture into data or questions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/callers")]
from replay import Review
from receipt import read, require


def _mask(bits):
    require(len(bits) == 25 and set(bits) <= {0, 1}, "mask")
    return "".join(map(str, bits))


def request(record, run):
    """Retain the original tags and the actual, ordered reduced insertions.

    The separate direct Lean receipt also checks the intermediate work arrays,
    pixel coordinates and every callback. This projection is smaller.
    """
    trace = record["seams"][run]
    require(trace[:3] == [[run], [222, 222, 127, 29, 1], [66, 66]], "chart request")
    require(trace[3:28].index(trace[2]) == 0 and trace[3:28].count(trace[2]) == 1, "anchor")
    edges, positions = trace[28:55], trace[80:105]
    rows = [list(row) for row in edges]
    index = 108
    axes = []
    for _ in range(2):
        require(trace[index] == [0, 5, 64], "expected anchor zero and budget five")
        index += 1
        forward, reverse, dual = (trace[index+n:index+n+27] for n in (0, 27, 54))
        expected = [[i, u, v] for i, (_, u, v, *_) in enumerate(edges)]
        require(reverse == expected[::-1] and [r[:3] for r in forward] == expected, "enumeration")
        require(dual == [r[3:] for r in forward], "dual disagreement")
        for row, (_, w, f) in zip(rows, dual, strict=True):
            require(w == row[5], "edge weight")
            row.append(f)
        index += 81 + 1 + 54
        groups = trace[index]
        index += 1
        arcs = []
        while len(trace[index]) == 6:
            i, *arc = trace[index]
            require(i == len(arcs), "arc insertion order")
            arcs.append(arc)
            index += 1
        axes.append(dict(groups=groups, arcs=arcs))
    require(len(trace) - index == 55, "chart output")
    for j, axis in enumerate(axes):
        axis["mask"] = _mask(trace[index+j])
    return dict(revision=f"{record['pin']:x}"[1:], build=f"{record['build']:x}"[1:],
                run=run, anchor=0, excess=5, rows=rows, positions=positions, x=axes[0], y=axes[1],
                both=_mask(trace[-2]), erasures=trace[-1])


def _write(path, obj):
    with path.open("x", encoding="ascii") as stream:
        json.dump(obj, stream, separators=(",", ":"), sort_keys=True)
        stream.write("\n")


def questions(folder, data, vertex, fixed):
    folder.mkdir()
    _write(folder / "roots.json", dict(format="entalith.roots/1", profile="address",
                                        modules=["Seam", "Corner"],
                                        roots=[dict(module="Corner", contract="relative")]))
    _write(folder / "Corner.json", dict(data, format="entalith.address/1", vertex=vertex, fixed=fixed))


def _line(*fields):
    return "  " + " ".join("n" + str(-x) if isinstance(x, int) and x < 0 else str(x)
                           for x in fields) + ";"


def project(folder, data, vertex, fixed):
    folder.mkdir()
    _write(folder / "project.json", dict(format="entalith.project/1",
        modules=[dict(name="Seam", exports=["bound"]), dict(name="Corner", exports=[])]))
    scope = f"run {data['run']} anchor {data['anchor']} excess {data['excess']}"
    lines = ["module Seam;", "import address;", f"contract chart = {scope};", "",
             f"graph trace revision {data['revision']} build {data['build']} {{"]
    lines.extend(_line("point", i, x, y) for i, (x, y) in enumerate(data["positions"]))
    lines.extend(_line("row", *row) for row in data["rows"])
    for index, key in enumerate(("x", "y")):
        axis = data[key]
        lines.extend([_line("axis", key, "mask", axis["mask"]), _line("groups", *axis["groups"])])
        lines.extend(_line("arc", *arc) for arc in axis["arcs"])
        lines.append(_line("reps", 2, 0, 3))
        # A proposal specific to this study. All alternatives face the energy
        # and displacement checks in the kernel, even on the negative path.
        other = []
        if "0" in axis["mask"]:
            other = [v[index] for v in data["positions"]]
            other[3] = 0
        lines.append(_line("alternative", *other))
    lines.extend([_line("both", data["both"]), _line("erasures", *data["erasures"]), "}", "",
                  "claim bound using certify(trace);", "conclude bound;", ""])
    (folder / "Seam.ent").write_text("\n".join(lines), encoding="ascii")
    mode = "fixed" if fixed else "movable"
    (folder / "Corner.ent").write_text("\n".join([
        "module Corner;", "import address;", f"contract relative = {mode} {scope};", "",
        "focus corner {", _line("vertex", vertex), "}", "",
        "claim chart using borrow(Seam, bound, corner);",
        "compose answer using locate(chart);", "conclude answer;", ""]), encoding="ascii")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("role", choices=["questions", "project"])
    p.add_argument("output", type=Path)
    p.add_argument("--capture", type=Path, required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--run", type=int, choices=range(3), required=True)
    p.add_argument("--vertex", type=int, choices=range(25), required=True)
    p.add_argument("--status", choices=["fixed", "movable"], required=True)
    args = p.parse_args()
    record, _ = read(args.capture, Review.load(), args.manifest)
    data = request(record, args.run)
    action = questions if args.role == "questions" else project
    action(args.output, data, args.vertex, args.status == "fixed")


if __name__ == "__main__":
    main()
