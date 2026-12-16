"""Check the numeric handoff's anchor and coverage separately from the kernel."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from replay import Review
from receipt import FILES, compare, encode, read, require


def probes(folder, digest):
    review = Review.load()
    first, second = read(folder, review, digest)
    control = deepcopy((first, second))
    control[1][0][6][0] ^= 1
    require(compare((first, second), control)["different_f32"] == 1, "missed a low bit")
    control[1][0][6][0] ^= 1 << 31
    try:
        compare((first, second), control)
    except AssertionError as exc:
        require("signs" in str(exc), str(exc))
    else:
        raise AssertionError("missed a sign")
    control = deepcopy((first, second))
    control[0]["seams"][0][0][0] ^= 1
    try:
        compare((first, second), control)
    except AssertionError as exc:
        require("different address seams" in str(exc), str(exc))
    else:
        raise AssertionError("missed a seam change")
    manifest = folder / "manifest.json"
    original = manifest.read_bytes()

    def reject(expected, why):
        try:
            read(folder, review, expected)
        except AssertionError as error:
            require(why in str(error), str(error))
            return
        raise AssertionError("modified capture admitted")

    reject("0" * 64, "supplied digest")
    for name in FILES:
        file = folder / name
        raw = file.read_bytes()
        file.write_bytes(raw + b" ")
        reject(digest, "changed capture")
        file.write_bytes(raw)
    for field in ("driver", "review", "commit", "format"):
        meta = json.loads(original)
        meta[field] = None
        manifest.write_bytes(encode(meta))
        reject(digest, "supplied digest")
        reject(sha256(encode(meta)).hexdigest(), f"mismatch for {field}")
    # Even updating both seals cannot reconcile a trace and a different
    # binary identity. The digest alone does not authenticate the collector.
    for name, body, reason in zip(FILES, [first, second], ["axis identity", "join identity"], strict=True):
        if name == "AddressMain.json":
            body["build"] ^= 1
        else:
            body[1][1][0] ^= 1
        file = folder / name
        raw = file.read_bytes()
        file.write_bytes(encode(body))
        meta = json.loads(original)
        meta["files"][name] = sha256(encode(body)).hexdigest()
        manifest.write_bytes(encode(meta))
        reject(sha256(encode(meta)).hexdigest(), reason)
        file.write_bytes(raw)
    manifest.write_bytes(original)
    read(folder, review, digest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("digest")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        for name in (*FILES, "manifest.json"):
            shutil.copyfile(args.capture / name, path / name)
        probes(path, args.digest)
        print("Thirteen changed bindings refused and original restored")
