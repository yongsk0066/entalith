"""Frame captured numbers for the kernel. No generated source or object code."""
from __future__ import annotations

from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import subprocess


def require(test, message):
    if not test:
        raise AssertionError(message)


def flatten(rows, count, length):
    require(len(rows) == count and all(len(r) == length for r in rows), "row widths")
    return list(chain.from_iterable(rows))


def address(data):
    [[config, rows, positions, a, b, signs, masks, both]] = data["PINNED"]
    [[u], [v]] = data["ARCS"]
    require(len(rows) == len(a) == len(b) == len(signs) == len(u) == len(v) == 5, "edge count")
    require(len(positions) == len(both) == 4 and len(masks) == 2, "vertex count")
    require(all(type(x) is bool for row in [*masks, both] for x in row), "mask type")
    return [config, *rows, *positions, a, b, signs, *u, *v, *[list(map(int, r)) for r in [*masks, both]]]


def seams(data):
    """Keep the order of both from_rows callbacks, incidences and all cut arcs."""
    require(len(data["NETWORK"]) == 6 and len(data["FORWARD"]) == len(data["REVERSE"]) == 162,
            "incomplete enumeration")
    traces = []
    offset = 0
    for i, (test, corners, pair) in enumerate(zip(data["SEAM"], data["CORNERS"], data["AXES"], strict=True)):
        variant, edges, labels, positions, x, y, erasures = test
        frame, target, points, selected, ids, dedup, returned = corners
        signs, first, second = pair
        require(variant == i and len(edges) == len(x) == len(y) == len(signs) == 27, "input rows")
        require(all(len(v) == 25 for v in (labels, positions, points, selected, ids, dedup)), "vertices")
        require(all(len(m) == 25 and all(type(v) is bool for v in m) for m in (first, second, returned)),
                "unexpected seam mask")
        rows = [[variant], frame, target, *points, *edges, *labels, *positions, x, y, signs]
        for j in (2*i, 2*i+1):
            config, dual, offsets, links, group, arcs = data["NETWORK"][j]
            require(len(dual) == 27 and len(offsets) == 26 and len(links) == 54 and len(group) == 25,
                    "incomplete axis")
            rows.append(config)
            for name in ("FORWARD", "REVERSE"):
                rows.extend(r for [r] in data[name][27*j:27*(j+1)])
            added = [row for [row] in data["INSERTED"][offset:offset + len(arcs)]]
            require([row[0] for row in added] == list(range(len(arcs))) and
                    [row[3:] for row in added] == arcs, "insertions differ from final network")
            offset += len(arcs)
            rows.extend([*dual, offsets, *links, group, *added])
        rows.extend([list(map(int, first)), list(map(int, second)), *selected, ids, *dedup,
                     list(map(int, returned)), erasures])
        require(all(type(v) is int for row in rows for v in row), "non-integer seam input")
        traces.append(rows)
    require(offset == len(data["INSERTED"]), "extra reduction events")
    require(len(traces) == 3, "missing seam invocation")
    return traces


def shifts(deltas):
    require(all(type(x) is int and -1 <= x <= 1 for x in flatten(deltas, len(deltas), 2)), "translation")
    return [(x+1) + 3*(y+1) for x, y in deltas]


def chart(data, i, pin, build):
    limits, table, choices, shape, facets = data["OPTIONS"][i]
    result, complete, clipped, budget, ledger, counts, selected, payload = data["CHART"][i]
    require(result == "feasible", "chart status")
    time, meta, xy, grid, decoded, again = data["RETURN"][i]
    [image] = data["RASTER"][i]
    [words] = data["CODEWORDS"][i]
    [measured] = data["GRID"][i]
    config = [*shape, *time, *limits, *shifts(table)]
    status = [meta[0], 1, int(complete), int(clipped), int(budget), int(ledger), *counts, *meta[1:]]
    body = [pin, build, image, config, facets]
    for coords, likelihood in [data["JOININPUT"][i], *data["SHIFT"][5*i:5*i+5]]:
        body.extend([flatten(coords, 841, 2), likelihood])
    return [*body, status, choices, shifts(selected), flatten(xy, 841, 2), grid, words, payload,
            *data["JOINCHOICE"][i], measured, decoded, again]


def clipped(data, limits, pin, build):
    [[_, base, masks, table]] = [row for row in data["TABLE"] if row[0] == limits]
    [[status, screen, collide, _, clipped, complete, budget, ledger, counts, choices, payload]] = [
        row for row in data["CAP"] if row[3] == limits and not row[1] and not row[2]]
    require(status == "Feasible", "cap status")
    report = [1, int(screen), int(collide), *limits, int(clipped), int(complete),
              int(budget), int(ledger), *counts]
    return [pin, build, base, *masks, flatten(table, 18, 1369), report, choices, payload]


def joins(data, revision, builds):
    pin = list(bytes.fromhex(revision))
    vision, codec = (list(bytes.fromhex(builds[p])) for p in ("qristal-vision", "qristal-codec"))
    [late] = data["LATE"]
    require(len(data["SHIFT"]) == 10 and len(data["TABLE"]) == 4, "missing option table")
    return [chart(data, 0, pin, vision), chart(data, 1, pin, vision),
            clipped(data, [64, 12], pin, codec), clipped(data, [81, 81], pin, codec), late]


FILES = ("AddressMain.json", "JoinMain.json")
FORMAT = "entalith.caller-study/2"
LIKELIHOODS = (6, 8, 10, 12, 14, 16, 21, 24, 27)


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def inputs(data, pin, builds):
    return (dict(pin=int("1" + pin, 16), build=int("1" + builds["qristal-vision"], 16),
                 rows=address(data), seams=seams(data)),
            joins(data, pin, builds))


def portable(records):
    """Keep every choice and option. Omit local builds and reduce f32s to signs."""
    _, tables = records
    chart_a, chart_b, missed, found, late = tables

    def chart_fields(row):
        require(len(row) == 30, "unexpected chart layout")
        return [[n >> 31 for n in values] if i in LIKELIHOODS else values
                for i, values in enumerate(row) if i != 1]

    result = [chart_fields(chart_a), chart_fields(chart_b),
              [missed[0], *missed[2:]], [found[0], *found[2:]], late]
    return sha256(encode(result)).hexdigest()


def compare(left, right):
    """Compare authenticated inputs, preserving repeated slots and row positions."""
    a, xs = left
    b, ys = right
    keys = {"pin", "build", "rows", "seams"}
    require(a.keys() == b.keys() == keys, "unexpected address layout")
    for field in ("pin", "rows", "seams"):
        require(encode(a[field]) == encode(b[field]), f"different address {field}")
    require(portable(left) == portable(right), "different chart fields or signs")
    differences = total = 0
    for x, y in zip(xs[:2], ys[:2], strict=True):
        for index in LIKELIHOODS:
            require(len(x[index]) == len(y[index]) == 841, "wrong grid size")
            for u, v in zip(x[index], y[index], strict=True):
                require(type(u) is type(v) is int and 0 <= u < 2**32 and 0 <= v < 2**32, "invalid f32")
                total += 1
                differences += int(u != v)
    return dict(address=sum(map(len, a["rows"])),
                seams=[sum(map(len, run)) for run in a["seams"]],
                f32=total, different_f32=differences)


def experiment():
    base = Path(__file__).resolve().parent
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(base.iterdir())
            if p.suffix in (".lean", ".py", ".rs")}


def anchor(review):
    return dict(format=FORMAT, commit=review.lock["qristal"]["commit"],
                review=review.identity, driver=experiment())


def write(folder, review, records, builds):
    folder.mkdir()
    files = {}
    for name, value in zip(FILES, records, strict=True):
        data = encode(value)
        files[name] = sha256(data).hexdigest()
        (folder / name).write_bytes(data)
    meta = dict(anchor(review), files=files, builds=builds, rust=subprocess.check_output(
        ["rustc", "+1.100.0", "-vV"], text=True).splitlines())
    raw = (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode("ascii")
    (folder / "manifest.json").write_bytes(raw)
    return sha256(raw).hexdigest()


def read(folder, review, expected):
    """Use a separately supplied manifest digest and fixed local filenames."""
    raw = (folder / "manifest.json").read_bytes()
    require(sha256(raw).hexdigest() == expected, "capture manifest differs from the supplied digest")
    meta = json.loads(raw)
    for key, expected_value in anchor(review).items():
        require(meta[key] == expected_value, f"capture mismatch for {key}")
    records = []
    for name in FILES:
        data = (folder / name).read_bytes()
        require(sha256(data).hexdigest() == meta["files"][name], f"changed capture {name}")
        value = json.loads(data)
        require(encode(value) == data, f"noncanonical capture {name}")
        records.append(value)
    axis, tables = records
    pin = meta["commit"]
    vision, codec = (meta["builds"][name] for name in ("qristal-vision", "qristal-codec"))
    require(axis["pin"] == int("1" + pin, 16) and axis["build"] == int("1" + vision, 16), "axis identity")
    for table, build in zip(tables[:4], (vision, vision, codec, codec), strict=True):
        require(bytes(table[0]).hex() == pin and bytes(table[1]).hex() == build, "join identity")
    return tuple(records)
