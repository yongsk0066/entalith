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
FORMAT = "entalith.caller-study/1"


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def inputs(data, pin, builds):
    return (dict(pin=int("1" + pin, 16), build=int("1" + builds["qristal-vision"], 16), rows=address(data)),
            joins(data, pin, builds))


def portable(records):
    """Keep every choice and option. Omit local builds and reduce f32s to signs."""
    _, tables = records
    chart_a, chart_b, missed, found, late = tables
    signs = {6, 8, 10, 12, 14, 16, 21, 24, 27}

    def chart_fields(row):
        require(len(row) == 30, "unexpected chart layout")
        return [[n >> 31 for n in values] if i in signs else values
                for i, values in enumerate(row) if i != 1]

    result = [chart_fields(chart_a), chart_fields(chart_b),
              [missed[0], *missed[2:]], [found[0], *found[2:]], late]
    return sha256(encode(result)).hexdigest()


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
