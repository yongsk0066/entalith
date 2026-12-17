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

OLD = "4b623fd4a72630f4906178bfc7d2cda01887fd95b4706c665bb52f578499cb88"
# Regenerated from the released sources. Keep the previous bytes fixed even
# if the current producer and auditor both change.
PACKETS = {
    "reader": "4b31746b2c76ecaa2e442746ae4fce4d1bcf871f7043bb8dfcd774dce2f3184e",
    "flag": "a05a38cb1e7c42ce7601aec1e044641f8ae17743a0f789577429d13f12e42f4e",
    "neighbor": "c59821ee25d07735f956e55045ddf8a1f40d0050c1c4422939363973b2649bfc",
    "product": "ce1e28682fbbde049a5eb1ed06b7c396eec46066c7d96c4d4ec5eaa4e79e7323",
    "session": "58ed2ce6c629b564cb577e3c81d63957284795004fd4f8e2c209ac0754f7b1aa",
    "sampling": "dbde90dc312ed1f884802e393f705da402683e90b5c5c47351d31f70880c12a9",
}
PROJECTS = {
    "board": "d258ca49aab60b8f280d5f758fecee6f6a7b5b40684304dc61544e31aec547b8",
    "literals": "777906af88cc256b188a0e0d1bc471d96adb564264a79059b3021bd3c2c3924b",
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
    require(before["bundle_sha256"] == PACKETS[name], (name, "0.8.0 packet changed"))
    after = issue(ROOT, work / f"{name}-new.vproof", previous)
    require(before.keys() == after.keys(), (name, "different report shape"))
    changed = {k for k in before if canonical(before[k]) != canonical(after[k])}
    require(changed == DRIFT, (name, changed))
    print(name, before["bundle_sha256"], after["bundle_sha256"], flush=True)


def project(work, previous, name):
    source = ROOT / "contracts" / name / "project.json"
    selected = ROOT / "goals" / name / "roots.json"

    def invoke(root, mode, path, expected):
        args = [sys.executable, "-ISB", root / "bin/entalith", mode, "--json", "--expect", selected]
        args += [source, "--bundle", path] if mode == "project" else [path, "--source", source]
        result = subprocess.run(args, cwd=work, capture_output=True, stdin=subprocess.DEVNULL, timeout=480)
        accepted = expected != "REJECTED"
        row = json.loads(result.stdout)
        require(result.returncode == int(not accepted) == row["code"]
                and row["mode"] == mode and row["approved"] is accepted and row["status"] == expected
                and row["bundle_sha256"] == digest(path)
                and row["review_sha256"] == digest(root / "review/inputs.toml"), (name, mode, expected))
        if not accepted:
            require("different review, policy or toolchain" in row["reason"] and "modules" not in row,
                    "wrong project refusal")
        return row

    def issue(root, path, other):
        issued = invoke(root, "project", path, "ACCEPTED")
        audited = invoke(root, "audit-project", path, "AUDITED")
        require(audited["work"] == {"kernel": None, "recipes": []}, "unexpected audit reuse")
        require(canonical(dict(issued, mode="audit-project", status="AUDITED", work=audited["work"]))
                == canonical(audited), (name, "audit differs"))
        denied = invoke(other, "audit-project", path, "REJECTED")
        for field in ("project_sha256", "selection_sha256"):
            require(audited[field] == denied[field], (name, field))
        return audited

    before = issue(previous, work / f"{name}-old.vproof", ROOT)
    require(before["bundle_sha256"] == PROJECTS[name], (name, "0.8.0 packet changed"))
    after = issue(ROOT, work / f"{name}-new.vproof", previous)
    print(name, before["bundle_sha256"], after["bundle_sha256"], flush=True)
    # Compare the audited reports only after each version has checked
    # its original bytes. A new project host changes proof identities.
    for key in ("review_sha256", "bundle_sha256"):
        require(before.pop(key) != after.pop(key), ("unchanged", key))
    require(before["environment"].pop("files") != after["environment"].pop("files"), "same host")
    for left, right in zip(before["modules"], after["modules"], strict=True):
        require(left.pop("proof_sha256") != right.pop("proof_sha256"), "reused proof identity")
        a, b = left.pop("export_sha256"), right.pop("export_sha256")
        require(a.keys() == b.keys() and all(a[k] != b[k] for k in a), "reused export identity")
    require(canonical(before) == canonical(after), (name, "proof or interpretation changed"))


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
                    require(left["reason"] == "expected import affine, wasm, sampling, codebook or reviewed name"
                            and right["reason"] == "expected import affine, wasm, sampling, codebook, address or reviewed name"
                            and right["status"] == "INVALID" and right["approved"] is False,
                            (case, "import diagnostic changed"))
            require(changed == expected, (case, changed, expected))
        print(count, "prior cases compared", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("previous", type=Path, nargs="?", help="trusted Entalith 0.8.0 checkout")
    mode.add_argument("--reports", type=Path, nargs=2, metavar=("OLD", "CURRENT"),
                      help="compare two full plan reports and their .contracts.json companions")
    args = parser.parse_args()
    if args.reports:
        compare_reports(*args.reports)
        return
    previous = args.previous.resolve()
    require(digest(previous / "review/inputs.toml") == OLD, "expected the 0.8.0 review")
    require(digest(ROOT / "review/inputs.toml") != OLD, "expected a new review")
    with tempfile.TemporaryDirectory(prefix="upgrade-") as tmp:
        work = Path(tmp)
        cases = list(examples(work))
        require([name for name, *_ in cases] == list(PACKETS), "different upgrade cases")
        for example in cases:
            check(work, previous, *example)
        for name in PROJECTS:
            project(work, previous, name)
    print("Eight packet pairs matched. Both reviews refused every packet from the other.")


if __name__ == "__main__":
    main()
