"""Compare a deterministic corpus of supported and unsupported binaries with Node."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/wasm")]
from images import measured, neighbor
from replay import Review, Workspace, call


def corpus(review):
    def family(name, data, mutate=False):
        return {"name": name, "bytes": list(data), "mutate": mutate}

    for name, module in (("product", "Product"), ("accumulate", "Accumulator")):
        yield family(name, measured(name, review.sources[f"review/{module}Image.lean"]), True)
    tiny = neighbor()
    yield family("neighbor", tiny, True)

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


if __name__ == "__main__":
    main()
