"""Exercise the format-1 handoff across two independently approved installations."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "experiments" / d) for d in ("editor", "sampling", "wasm")]
from fixtures import image
from images import measured, neighbor
from reference import checksum_source

OLD = "67efe9e8730540f6ed794f36737031a1bf0abe81e6671e4f105aaad830f36e96"
# Regenerated from the released sources. Keep the previous bytes fixed even
# if the current producer and auditor both change.
PACKETS = {
    "reader": "152c56f1eb69e7e9a3bd0a5ef77e2dce9f9fab3acd9c14c211f46659e533dedb",
    "flag": "03cfcb5b24b838ca5b96ca7603c8d898b1cf336a0c90625899508b737c78c292",
    "neighbor": "1dff0a52f9fbff3a6da57514903525d8ce5d6743f776b76fdf1e98d6a8ad8ca7",
    "product": "529d8d946c11381f76e4cff160da74577d8f02b949b187a10f582f359d443522",
    "session": "0fec58c442ee4ddd4539d90093bf334db3e3d676a08d66e32daecbf2f1a22c75",
    "sampling": "4b1be47f7b69b73c23b4635582565bbfe9784cdfa53c1895d6442319d3d577ec",
}
DRIFT = {"review_sha256", "inputs_sha256", "bundle_sha256"}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def examples(work):
    def write(name, data):
        path = work / name
        path.write_bytes(data)
        return path

    def wasm(name, declaration):
        src = ROOT / "review" / f"{declaration}Image.lean"
        return write(name + ".wasm", measured(name, src.read_bytes()))

    contracts, goals = ROOT / "contracts", ROOT / "goals"
    yield "reader", contracts / "covered.ent", "reader17", None
    crc = write("flag.ent", checksum_source("a3ff").encode("ascii"))
    yield "flag", crc, ROOT / "experiments/checksum/seven.json", None
    yield "neighbor", contracts / "neighbor.ent", goals / "neighbor.json", write("neighbor.wasm", neighbor())
    yield "product", contracts / "product.ent", "product", wasm("product", "Product")
    yield "session", contracts / "session.ent", goals / "session.json", wasm("accumulate", "Accumulator")
    yield ("sampling", contracts / "sampling/early.ent", goals / "sampling/reader.json",
           write("reader.wasm", image()))


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def check(work, previous, name, source, goal, artifact):
    def invoke(root, mode, packet, expected):
        args = [sys.executable, "-ISB", root / "bin/entalith", mode, "--json", "--expect", goal]
        if artifact:
            args += ["--artifact", artifact]
        args += [source, "--bundle", packet] if mode == "verify" else [packet, "--source", source]
        proc = subprocess.run(args, cwd=work, capture_output=True, check=False,
                              stdin=subprocess.DEVNULL, timeout=480)
        accepted = expected != "REJECTED"
        require(proc.returncode == int(not accepted), (name, expected, proc.stderr[-500:]))
        row = json.loads(proc.stdout)
        require(row["approved"] is accepted and row["status"] == expected and row["mode"] == mode
                and row["code"] == proc.returncode and row["bundle_sha256"] == digest(packet)
                and row["source_sha256"] == digest(source)
                and row.get("artifact_sha256") == (digest(artifact) if artifact else None)
                and row["review_sha256"] == digest(root / "review/inputs.toml"), (name, mode, expected))
        if not accepted:
            require(row["reason"] == "bundle belongs to a different review" and "inputs_sha256" not in row,
                    (name, "wrong reason for refusal"))
        return row

    def issue(root, packet, other):
        verified = invoke(root, "verify", packet, "ACCEPTED")
        audited = invoke(root, "audit", packet, "AUDITED")
        require(canonical(dict(verified, mode="audit", status="AUDITED")) == canonical(audited),
                (name, "audit differed from issuance"))
        refused = invoke(other, "audit", packet, "REJECTED")
        require(refused["goal_sha256"] == audited["goal_sha256"], (name, "different question"))
        return audited

    before = issue(previous, work / f"{name}-old.vproof", ROOT)
    require(before["bundle_sha256"] == PACKETS[name], (name, "0.6.0 packet changed"))
    after = issue(ROOT, work / f"{name}-new.vproof", previous)
    require(before.keys() == after.keys(), (name, "different report shape"))
    changed = {k for k in before if canonical(before[k]) != canonical(after[k])}
    require(changed == DRIFT, (name, changed))
    print(name, before["bundle_sha256"], after["bundle_sha256"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="trusted Entalith 0.6.0 checkout")
    previous = parser.parse_args().previous.resolve()
    require(digest(previous / "review/inputs.toml") == OLD, "expected the 0.6.0 review")
    require(digest(ROOT / "review/inputs.toml") != OLD, "expected a new review")
    with tempfile.TemporaryDirectory(prefix="upgrade-") as tmp:
        work = Path(tmp)
        cases = list(examples(work))
        require([name for name, *_ in cases] == list(PACKETS), "different upgrade cases")
        for example in cases:
            check(work, previous, *example)
    print("Six packet pairs matched. Both reviews refused every packet from the other.")


if __name__ == "__main__":
    main()
