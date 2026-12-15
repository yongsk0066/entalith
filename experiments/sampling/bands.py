"""Compare both screens to exhaustive enumeration over the calibrated domain."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def calibrations(engine):
    # Both projections read only the ideal sum. Group the rivals by this
    # key and actual engine return, retaining their full multiplicity.
    values = None if engine is None else json.loads((engine / "oracle.json").read_bytes())["values"]
    if engine is not None:
        require(type(values) is list and len(values) == 65536 and all(type(v) is int for v in values),
                "engine values")
    examples = {}
    population = Counter()
    for x in range(256):
        for y in range(256):
            measured = 2*((x+y+1)//2)
            if values is not None:
                require(values[256*x+y] == measured, (x, y, measured))
                measured = values[256*x+y]
            for u in range(max(0, 4*x-1), min(1020, 4*x+1)+1):
                for v in range(max(0, 4*y-1), min(1020, 4*y+1)+1):
                    examples[u+v] = [[x, y], [u, v]]
                    population[u+v, measured] += 1
    require(sum(population.values()) == 586756 and len(examples) == 2041, "calibration")
    return [examples[i] for i in range(2041)], population


def scan(execute, engine=None):
    examples, population = calibrations(engine)
    rows = execute(examples).splitlines()
    require(len(rows) == 512, "observation count")

    # At each center c, one witness with taps (c/2, c/2) establishes a5.
    # A rival has output 7c. Test the same rival against both windows.
    table = ["| Window | True unique | Nearest rivals | Symmetric misses | Directed misses | "
             "Symmetric without spacing | Directed without spacing |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for width, label in [(0, "Point"), (1, "Expanded")]:
        total = near = hits = 0
        misses = [0, 0]
        raw = [0, 0]
        for c in range(0, 511, 2):
            lo, hi = max(0, c-width), min(510, c+width)
            row = rows[c+width]
            require(len(row) == 2041 and row == rows[c], (c, width))
            # The only even half code in this window is c.
            for ideal, digit in enumerate(row):
                expected = int(ideal-6 <= 4*c <= ideal+6) + 2*int(ideal-2 <= 4*c <= ideal+6)
                require(digit == 48 + expected, (c, width, ideal, digit))
            for (ideal, result), count in population.items():
                bits = row[ideal] - 48
                if lo <= result <= hi:
                    require(bits == 3 and result == c, (c, width, ideal, result))
                    hits += count
                    continue
                total += count
                nearest = abs(result-c) == 2
                if nearest:
                    near += count
                for i, down in enumerate([6, 2]):
                    if max(4*lo, ideal-down) <= min(4*hi, ideal+6):
                        raw[i] += count
                    if bits & (1 << i):
                        require(nearest, (c, width, ideal, result))
                        misses[i] += count
        require(hits == 586756 and total == hits*255, "engine counts")
        table.append("| " + label + " | " + " | ".join(
            f"{n:,}" for n in [total, near, *misses, *raw]) + " |")
    return "\n".join(table)


def all_bands(stream, population):
    # Pack each output row into an integer, one byte per ideal sum. OR
    # combines the two independent flags across a union of singleton bands.
    empty = int.from_bytes(b"0" * 2041, "little")
    allowed = [0] * 511
    for v in range(0, 511, 2):
        cells = bytearray(2041)
        for ideal in range(len(cells)):
            distance = 4*v - ideal
            if abs(distance) <= 6:
                cells[ideal] |= 1
            if -2 <= distance <= 6:
                cells[ideal] |= 2
        allowed[v] = int.from_bytes(cells, "little")

    # If a measured return hits the band then both bits must survive.
    hits = [0] * 511
    for ideal, result in population:
        hits[result] |= 3 << (8*ideal)
    count = 0
    for lo in range(511):
        expected, required = empty, 0
        for hi in range(lo, 511):
            expected |= allowed[hi]
            required |= hits[hi]
            line = stream.readline()
            require(len(line) == 2042 and line.endswith(b"\n"), (lo, hi, "bad row"))
            actual = int.from_bytes(line[:-1], "little")
            require(actual & required == required, (lo, hi, "lost a measured return"))
            require(actual == expected, (lo, hi, "different overlap"))
            count += 1
    require(not stream.read(1) and count == 130816, "observation count")
    return count, count*2041*2


def exhaustive(engine, folder):
    # Compile only the two reviewed arithmetic modules and the test driver.
    # The native executable has no role in verification or packet audit.
    sys.path.insert(0, str(ROOT / "tools"))
    from replay import Review, Workspace, call, installation
    examples, population = calibrations(engine)
    review = Review.load()
    prefix = installation(None, review)
    ws = Workspace(review, folder, installed=prefix)
    ws.stage("library.sampling.Mean", emit_c=True)
    (folder / "Bands.lean").write_bytes((ROOT / "tests/Bands.lean").read_bytes())
    (folder / "inputs.json").write_text(json.dumps(examples), encoding="ascii")
    call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "-c", "Bands.c",
          "Bands.lean"], folder, ws.env)
    call([prefix / "bin/leanc", "-O2", "-leanshared", "-Xlinker", "-rpath", "-Xlinker",
          prefix / "lib/lean", "-o", "bands", *sorted(folder.rglob("*.c")), "-lleanshared"],
         folder, ws.env)
    with subprocess.Popen([folder / "bands", "inputs.json", "all"], cwd=folder, env=ws.env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as process:
        result = all_bands(process.stdout, population)
        require(process.wait() == 0, "band enumeration failed")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="entalith-bands-") as temp:
        print("Observation bands and screen decisions", exhaustive(args.engine, Path(temp)))
