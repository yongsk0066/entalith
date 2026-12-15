"""Fresh, server-free invocations against the public editor fixtures."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zlib import crc32

from client import ROOT, neighbor


def cli(command: str, source: Path | None, expect, *, artifact=None, bundle=None) -> dict:
    with tempfile.TemporaryDirectory(prefix="outside-") as tmp:
        args = [sys.executable, "-ISB", ROOT / "bin/entalith", command, "--expect", expect, "--json"]
        if artifact:
            args += ["--artifact", artifact]
        if command == "audit":
            args.append(bundle)
            if source is not None:
                args += ["--source", source]
        else:
            args.append(source)
            if bundle:
                args += ["--bundle", bundle]
        proc = subprocess.run(args, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, timeout=360)
        if proc.returncode not in range(4) or not proc.stdout:
            raise RuntimeError(proc.stderr.decode()[-600:])
        report = json.loads(proc.stdout)
        if proc.returncode != report["code"]:
            raise RuntimeError("CLI status differs from process exit")
        return report


def altered(goal, image, *, rollback=False):
    data = json.loads(goal.read_bytes())
    data["image_sha256"] = sha256(image).hexdigest()
    if rollback:
        data["events"][3][2] = 0
    return json.dumps(data, indent=2) + "\n"


def checksum_source(payload: str) -> str:
    """Use two payloads outside the fixture. Compare their actual CRC32 bits."""
    record = bytes.fromhex("42" + payload)
    if (crc32(record) & 0x9159) != {"c800": 0x9158, "a3ff": 0x8019}[payload]:
        raise AssertionError("unexpected checksum observation")
    witness = "".join(f"{byte:08b}"[::-1] for byte in record[1:])
    original = (ROOT / "experiments/checksum/seven.ent").read_text()
    source = original.replace("witness 1001001100000000;", f"witness {witness};")
    if source == original:
        raise AssertionError("missing second witness")
    return source


def reference():
    with tempfile.TemporaryDirectory(prefix="reference-") as tmp:
        work = Path(tmp)
        contracts = ROOT / "contracts"
        covered, trace = contracts / "covered.ent", contracts / "neighbor.ent"
        goal = ROOT / "goals/neighbor.json"
        image, reader, edge = work / "edge.wasm", work / "reader.vproof", work / "edge.vproof"
        reports = {}

        def check(key, mode, source, expect, **params):
            r = reports[key] = cli(mode, source, expect, **params)
            print("CLI", key, r["status"], r.get("line", ""), flush=True)

        check("paused", "verify", contracts / "paused.ent", "reader17")
        check("covered", "verify", covered, "reader17", bundle=reader)
        check("stale", "verify", contracts / "stale.ent", "reader17")
        check("reader-audit", "audit", covered, "reader17", bundle=reader)
        crc, proof = work / "crc.ent", work / "flag.vproof"
        expected = ROOT / "experiments/checksum/seven.json"
        crc.write_text(checksum_source("c800"))
        check("checksum-shape", "check", crc, expected)
        check("checksum-bad", "verify", crc, expected)
        crc.write_text(checksum_source("a3ff"))
        check("checksum", "verify", crc, expected, bundle=proof)
        check("checksum-audit", "audit", crc, expected, bundle=proof)
        image.write_bytes(neighbor())
        check("neighbor", "verify", trace, goal, artifact=image, bundle=edge)
        check("embedded", "audit", trace, goal, bundle=edge)
        check("supplied", "audit", trace, goal, artifact=image, bundle=edge)
        new, bad = work / "revised.json", work / "bad.ent"
        bad.write_text(trace.read_text().replace("equals 3;", "equals 0;"))
        new.write_text(altered(goal, neighbor(), rollback=True))
        check("rollback", "verify", bad, new, artifact=image)
        image.write_bytes(neighbor()[:-1] + bytes([43]))
        check("digest", "verify", trace, goal, artifact=image)
        new.write_text(altered(goal, image.read_bytes()))
        for cmd in ("check", "verify"):
            check(cmd, cmd, trace, new, artifact=image)
        return reports


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as file:
        json.dump(reference(), file, sort_keys=True)
