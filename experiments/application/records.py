"""Transpose fixed-width measured records. Recheck their original byte order first."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CASES = ("base", "one", "two")
# Input bits and return bytes, in increasing input and slot order.
SHAPES = {"join": (12, 2), "registry": (8, 8)}


def tables(domain, raw, observations):
    n, width = SHAPES[domain]
    header, *rows = raw.decode("ascii").splitlines()
    if header != "input\tbase\tone\ttwo" or len(rows) != 2**n:
        raise ValueError("expected three complete tables")
    results = {key: bytearray() for key in CASES}
    for i, row in enumerate(rows):
        key, *entries = row.split("\t")
        if key != f"{i:0{n // 4}x}":
            raise ValueError("incorrect assignment order")
        for name, record in zip(CASES, entries, strict=True):
            if len(record) != width * 2 or not re.fullmatch("[0-9a-f]+", record):
                raise ValueError("invalid return bytes")
            results[name].extend(bytes.fromhex(record))
    for name, data in results.items():
        call = observations[name]
        pins = ([call[k]["table"] for k in ("captured", "negative")] if domain == "join"
                else [call["sha256"]])
        if any(sha256(data).hexdigest() != pin for pin in pins):
            raise ValueError("different measured table")
    return results


def read(domain):
    here = HERE / domain
    observations = json.loads((here / "observations.json").read_bytes())
    return tables(domain, (here / "returns.tsv").read_bytes(), observations), observations


def transpose(data, width):
    """Bit j of return i becomes bit i in column j. Byte zero comes first."""
    words = [int.from_bytes(data[n:n+width], "little") for n in range(0, len(data), width)]
    return [sum(((word >> j) & 1) << i for i, word in enumerate(words)) for j in range(8 * width)]


def records(domain):
    data, observations = read(domain)
    width = SHAPES[domain][1]
    if domain == "registry":
        spec = json.loads((HERE / "registry/negative.json").read_bytes())
        mask = bytes.fromhex(spec["mask"])
    for task in CASES:
        raw = data[task]
        if domain == "join":
            retained, control = (bytes.fromhex(observations[task][name]["output"])
                                 for name in ("captured", "negative"))
        else:
            retained = b"\0" + bytes.fromhex(spec["retained"])
            start = spec["input"] * width
            negative = raw[start+1:start+width]
            control = b"\0" + bytes(x & y for x, y in zip(negative, mask, strict=True))
        yield dict(columns=transpose(raw, width), retained=int.from_bytes(retained, "little"),
                   control=int.from_bytes(control, "little"))
