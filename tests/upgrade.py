"""Exercise single-file and project handoffs across two independently approved installations."""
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

OLD = "76d4b9ea9ade9154ed36d14ae4ea0305545da815b5cd2a75cf14d3781525c6fd"
# Regenerated from the released sources. Keep the previous bytes fixed even
# if the current producer and auditor both change.
PACKETS = {
    "reader": "e7a56f605f9969067c179a9ff0603e26964a016fc22d7bf14e086f10cac8e881",
    "flag": "0cff7804a3aee78f454c942223303892370db1318e0b47eef4689d17db9c4dac",
    "neighbor": "a250e1339deb8d2019b407fa8de6c5c4ce73289acb9648cd753998a5eaceef77",
    "product": "25fec81f5b25cf529a89b2a8eeb53bfe5abf34fbf3b79b61f5a3e8123ce79604",
    "session": "c9a8a2d82883d85c6f7e4b797070e80f1baff9588e01049abcd992a9a172de4e",
    "sampling": "b722030d894917a8e2bf8956fb5efc111569a946b55a687e97355f5eeee40356",
}
BOARD = "60340c636b5ce3db09a5ef9b7d8179401dd8ba03e40c16e6b61dc39729e39a3f"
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
    require(before["bundle_sha256"] == PACKETS[name], (name, "0.7.0 packet changed"))
    after = issue(ROOT, work / f"{name}-new.vproof", previous)
    require(before.keys() == after.keys(), (name, "different report shape"))
    changed = {k for k in before if canonical(before[k]) != canonical(after[k])}
    require(changed == DRIFT, (name, changed))
    print(name, before["bundle_sha256"], after["bundle_sha256"], flush=True)


def project(work, previous):
    source = ROOT / "contracts/board/project.json"
    selected = ROOT / "goals/board/roots.json"

    def invoke(root, mode, path, expected):
        args = [sys.executable, "-ISB", root / "bin/entalith", mode, "--json", "--expect", selected]
        args += [source, "--bundle", path] if mode == "project" else [path, "--source", source]
        result = subprocess.run(args, cwd=work, capture_output=True, stdin=subprocess.DEVNULL, timeout=480)
        accepted = expected != "REJECTED"
        row = json.loads(result.stdout)
        require(result.returncode == int(not accepted) == row["code"]
                and row["mode"] == mode and row["approved"] is accepted and row["status"] == expected
                and row["bundle_sha256"] == digest(path)
                and row["review_sha256"] == digest(root / "review/inputs.toml"), ("board", mode, expected))
        if not accepted:
            require("different review, policy or toolchain" in row["reason"] and "modules" not in row,
                    "wrong project refusal")
        return row

    def issue(root, path, other):
        issued = invoke(root, "project", path, "ACCEPTED")
        audited = invoke(root, "audit-project", path, "AUDITED")
        require(audited["work"] == {"kernel": None, "recipes": []}, "unexpected audit reuse")
        require(canonical(dict(issued, mode="audit-project", status="AUDITED", work=audited["work"]))
                == canonical(audited), "board audit differs")
        denied = invoke(other, "audit-project", path, "REJECTED")
        for field in ("project_sha256", "selection_sha256"):
            require(audited[field] == denied[field], ("board", field))
        return audited

    before = issue(previous, work / "board-old.vproof", ROOT)
    require(before["bundle_sha256"] == BOARD, "0.7.0 board packet changed")
    after = issue(ROOT, work / "board-new.vproof", previous)
    print("board", before["bundle_sha256"], after["bundle_sha256"], flush=True)
    # Compare the audited reports only after each version has checked
    # its original bytes. A new project host changes proof identities.
    for key in ("review_sha256", "bundle_sha256"):
        require(before.pop(key) != after.pop(key), ("unchanged", key))
    require(before["environment"].pop("files") != after["environment"].pop("files"), "same host")
    for left, right in zip(before["modules"], after["modules"], strict=True):
        require(left.pop("proof_sha256") != right.pop("proof_sha256"), "reused proof identity")
        a, b = left.pop("export_sha256"), right.pop("export_sha256")
        require(a.keys() == b.keys() and all(a[k] != b[k] for k in a), "reused export identity")
        # In 0.8 an import can name an observation branch or a codebook
        # filter. Rename only the old key and preserve its value and span.
        for edge in left["edges"]:
            require("branch" in edge and "subject" not in edge, "unexpected 0.7 import")
            edge["subject"] = edge.pop("branch")
    require(canonical(before) == canonical(after), "board proof or interpretation changed")


def compare_reports(previous: Path, current: Path):
    """Compare the upstream runs, including types, invalid inputs and their diagnostics."""
    new = digest(ROOT / "review/inputs.toml")
    notices = {"no-import", "solver-import"}
    for suffix, count, review in [
        ("", 102, "test_base_review_sha256"),
        (".contracts.json", 144, "review_sha256"),
    ]:
        a, b = [json.loads(p.with_name(p.name + suffix).read_bytes()) for p in (previous, current)]
        require(len(a) == count and a.keys() == b.keys(), ("different cases", suffix))
        if suffix:
            require(notices <= a.keys(), "missing import diagnostics")
        for case, left in a.items():
            right = b[case]
            require(left[review] == OLD and right[review] == new, (case, "different reviews"))
            require(left.keys() == right.keys(), (case, "different report shape"))
            changed = {k for k in left if canonical(left[k]) != canonical(right[k])}
            expected = {review}
            if suffix:
                expected.add("inputs_sha256")
                if case in notices:
                    expected.add("reason")
                    require(left["reason"] == "expected import affine, wasm, sampling or reviewed name"
                            and right["reason"] == "expected import affine, wasm, sampling, codebook or reviewed name"
                            and right["status"] == "INVALID" and right["approved"] is False,
                            (case, "import diagnostic changed"))
            require(changed == expected, (case, changed, expected))
        print(count, "prior cases compared", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("previous", type=Path, nargs="?", help="trusted Entalith 0.7.0 checkout")
    mode.add_argument("--reports", type=Path, nargs=2, metavar=("OLD", "CURRENT"),
                      help="compare two full plan reports and their .contracts.json companions")
    args = parser.parse_args()
    if args.reports:
        compare_reports(*args.reports)
        return
    previous = args.previous.resolve()
    require(digest(previous / "review/inputs.toml") == OLD, "expected the 0.7.0 review")
    require(digest(ROOT / "review/inputs.toml") != OLD, "expected a new review")
    with tempfile.TemporaryDirectory(prefix="upgrade-") as tmp:
        work = Path(tmp)
        cases = list(examples(work))
        require([name for name, *_ in cases] == list(PACKETS), "different upgrade cases")
        for example in cases:
            check(work, previous, *example)
        project(work, previous)
    print("Seven packet pairs matched. Both reviews refused every packet from the other.")


if __name__ == "__main__":
    main()
