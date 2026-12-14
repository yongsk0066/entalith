"""Compare a deterministic corpus of supported and unsupported binaries with Node."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/wasm"), str(HERE)]
from assembled import PROGRAMS
from images import measured, neighbor
from replay import Review, Workspace, call


def shape_cases(tiny):
    # Exercise all combinations of four optional pieces. The instruction
    # sequence never relies on a local, segment, table or control label.
    header = tiny.split(b"\x0a\x15")[0]
    table_bytes = bytes.fromhex("04 05 0170010101")
    trailer = tiny[-9:]

    def body(code, local=True, table=True):
        decl = b"\x01\x01\x7f" if local else b"\x00"
        ops = decl + code + b"\x0b"
        start = header if table else header.replace(table_bytes, b"")
        return start + bytes([10, len(ops) + 2, 1, len(ops)]) + ops

    for table, local, block, data in product((False, True), repeat=4):
        code = (b"\x02\x40\x0b" if block else b"") + b"\x20\x00"
        yield body(code, local, table) + (trailer if data else b""), True

    for code in ("2002", "200021022000", "20002202"):
        yield body(bytes.fromhex(code), local=False), False
    for code in ("024002400b0b2000", "02400b02400b2000", "20000d002001"):
        yield body(bytes.fromhex(code)), False

    plain = body(b"\x20\x00", local=False, table=False)
    for cut in range(1, len(trailer)):
        yield plain + trailer[:cut], False
    for bad in (b"\x00", trailer + b"\x00", trailer * 2):
        yield plain + bad, False


def corpus(review):
    def family(name, data, mutate=False):
        return {"name": name, "bytes": list(data), "mutate": mutate}

    for name, module in (("product", "Product"), ("accumulate", "Accumulator")):
        yield family(name, measured(name, review.sources[f"review/{module}Image.lean"]), True)
    tiny = neighbor()
    yield family("neighbor", tiny, True)
    for name, (_, data) in PROGRAMS.items():
        yield family(name, data, True)
    for data, accepted in shape_cases(tiny):
        yield dict(family("neighbor", data), accepted=accepted)

    # Isolate the last group of both kinds of LEB32. Every terminal
    # pattern occurs once. Also exercise redundant representations.
    header = tiny.split(b"\x0a\x15")[0]
    data = tiny[-9:]

    def expression(code):
        body = b"\x01\x01\x7f" + code + b"\x0b"
        if len(body) > 125:
            raise ValueError("expected a one-byte body length")
        framed = bytes([10, len(body)+2, 1, len(body)]) + body
        return family("neighbor", header + framed + data)

    for op in ("41", "20002d00"):
        for last in range(128):
            yield expression(bytes.fromhex("02400b" + op + "80808080") + bytes([last]))
    for length in range(4):
        yield expression(bytes.fromhex("02400b41" + "80"*length + "00"))
        yield expression(bytes.fromhex("02400b41" + "ff"*length + "7f"))
    for code in ("02400b41", "02400b41808080808000", "02400b20002d0100",
                 "02400b2003", "02400b", "02400b41ff0141016a", "02400b4101410173",
                 "024041010d000b2000", "024041000d010b2000", "024041000d000b2000"):
        yield expression(bytes.fromhex(code))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare supported outcomes with the record")
    args = parser.parse_args()
    review = Review.load()
    with TemporaryDirectory() as d:
        tmp = Path(d)
        families = list(corpus(review))
        (tmp / "families.json").write_text(json.dumps(families))
        ws = Workspace(review, tmp)
        ws.stage("library.wasm.Module")
        (tmp / "Probe.lean").write_bytes((HERE / "Probe.lean").read_bytes())
        values = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                       "Probe.lean", "families.json"], tmp, ws.env, timeout=900)
        (tmp / "lean.txt").write_bytes(values)
        result = call(["node", HERE / "engine.mjs", "families.json", "lean.txt"], tmp,
                      timeout=300)
        print(result.decode(), end="")
        if args.check:
            # Host versions may disagree on features outside the fragment.
            # They must still agree on every accepted binary and observation.
            def supported(groups):
                return {name: tuple(row[k] for k in ("files", "instantiationFailed", "executed",
                                                     "returned", "trapped"))
                        for name, row in groups.items()}

            stored = json.loads((HERE / "decoder.json").read_bytes())
            if supported(json.loads(result)) != supported(stored):
                raise ValueError("supported outcomes changed")


if __name__ == "__main__":
    main()
