"""Check the numeric handoff's anchor and coverage separately from the kernel."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from replay import Review
from receipt import FILES, encode, read, require


def probes(folder, digest):
    review = Review.load()
    first, second = read(folder, review, digest)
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
