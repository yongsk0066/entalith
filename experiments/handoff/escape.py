"""Replay an independently authored Syn caller, its two-word filter and stronger readings."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ESC = HERE / "escape"
BOOK = ESC / "codebook"
CLI = ROOT / "bin/entalith"
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(HERE.parent / "application")]
from controls import Goal, decode, read, require, table
from drivers import run_study
from registry.components import images
from replay import Review, Workspace, digest, installation

CASES = (
    ("base", "Original", "High", "bank", [214, 215]),
    ("base", "Original", "AllBits", "exact", [214, 215]),
    ("one", "Reverse", "Moved", "reverse", [107, 235]),
)


def readouts(tables, folder):
    code = list(images(folder))
    archive, _ = read("registry")
    for writer, _, name, example, expected in CASES:
        data = (tables / f"{writer}.bin").read_bytes()
        query = BOOK / f"reviewer/{name}.json"
        spec = decode(query.read_bytes())
        records = bytes.fromhex("".join(spec["records"]))
        require(data == archive[writer] == records and len(data) == 2048, "different measurement")
        hits = json.loads(subprocess.check_output(["node", HERE / "escape.mjs", *code, query],
                                                  input=data, timeout=30))
        require(hits == expected, "filter disagreement")
        goal = Goal.from_file((ESC / f"{example}.json").read_bytes())
        allowed = {int(word[::-1], 2): reading for word, reading in table(goal).items()}
        shift = 0 if example == "exact" else 5
        from_input = {x: f"{x >> shift:0{8-shift}b}"[::-1] for x in hits}
        from_slot = {x: data[8*x] >> shift for x in hits}
        require(allowed == from_input, "affine model differs")
        if writer == "one":
            require([x >> shift for x in hits] == [3, 7] and set(from_slot.values()) == {6},
                    "missing field interpretation control")
        print(name, "inputs", hits, "original readings", from_input, "constructor field", from_slot)


def studies():
    for _, provider, name, example, _ in CASES:
        yield dict(data=(BOOK / f"author/{provider}.ent").read_text("ascii"),
                   plan=(BOOK / f"author/{name}.ent").read_text("ascii"),
                   question=(BOOK / f"reviewer/{name}.json").read_text("ascii"),
                   original=(ESC / f"{example}.json").read_text("ascii"))


def connect(folder):
    review = Review.load()
    modules = ("callers.Audit", "application.Reading", "application.Translation",
               "application.Planes", "application.Storage", "application.Consumer",
               "application.Literal", "application.BookProof", "handoff.Token")
    report = run_study(Workspace(review, folder, installed=installation(None, review)),
                       "handoff.TokenMain", modules, list(studies()))
    require(report["linked"] == 3 and set(report["axioms"]) == {"propext", "Quot.sound"},
            "incomplete caller proof")
    print("Caller links", report["linked"], "declarations", report["dependencies"], report["axioms"])


def replace(path, old, new):
    text = path.read_text("ascii")
    require(text.count(old) == 1, old)
    path.write_text(text.replace(old, new), "ascii")


def challenge(folder):
    """Change one measured byte or the interpretation of the same accepted inputs."""
    commands = []
    for name, bit in (("omitted", 1), ("retained", 2), ("field", 0)):
        target = folder / name
        shutil.copytree(BOOK, target)
        if bit:
            for path in ("author/Original.ent", "reviewer/High.json", "reviewer/AllBits.json"):
                replace(target / path, "d662275c78443627", f"d662275c7844{54 ^ bit:02x}27")
            original = read("registry")[0]["base"]
            for key in ("High", "AllBits"):
                spec = decode((target / f"reviewer/{key}.json").read_bytes())
                after = bytes.fromhex("".join(spec["records"]))
                delta = [(i, x ^ y) for i, (x, y) in enumerate(zip(original, after, strict=True)) if x != y]
                require(delta == [(1718, bit)], "mutation locality")
        else:
            path = target / "author/Moved.ent"
            replace(path, "conflict under 224", "unique 192 under 224")
            replace(path, "witness 107 235", "witness 107")
            replace(path, "refute(encoded)", "recover(encoded)")
            replace(target / "reviewer/Moved.json", '"answer":"conflict"', '"answer":192')
        commands.append(dict(project=str(target / "author/project.json"),
                             expect=str(target / "reviewer/roots.json"), bundle=str(target / "bad.vproof")))
    batch = "".join(json.dumps(cmd) + "\n" for cmd in commands)
    result = subprocess.run([CLI, "session", "--json"], input=batch, capture_output=True,
                            text=True, timeout=300)
    require(result.returncode == 1, "expected session refusals")
    for i, (cmd, line) in enumerate(zip(commands, result.stdout.splitlines(), strict=True)):
        item = json.loads(line)
        report = item["report"]
        require(not item["closed"] and not report["approved"] and report["code"] == 1
                and not Path(cmd["bundle"]).exists(), "unexpected issuance")
        modules = {m["name"]: m["report"] for m in report["modules"]}
        codes = [m["code"] for m in modules.values()]
        if i < 2:
            require(codes == [1, 1, 1, 0, 0] and not modules["Original"]["checked"]
                    and modules["Original"]["reason"] == "a mapped byte or codeword differs from the recorded return"
                    and modules["High"]["reason"] == modules["AllBits"]["reason"]
                    == "missing checked export Original.correct", "incorrect recorded-byte diagnosis")
        else:
            require(codes == [0, 0, 0, 0, 1] and modules["Moved"]["checked"] == ["Conforms at 1217, width 7"]
                    and modules["Moved"]["reason"] == "incompatible witness or reading fails on a compatible input",
                    "incorrect field diagnosis")
        print("Changed", Path(cmd["project"]).parents[1].name, "module codes", codes)


def exchange(folder):
    pins = dict(line.split()[::-1] for line in (ESC / "SHA256SUMS").read_text().splitlines())
    for name in ("bank", "exact", "reverse", "escaped"):
        project = name == "escaped"
        if project:
            source, question, claim = BOOK / "author/project.json", BOOK / "reviewer/roots.json", []
        else:
            source = ESC / ("Digit.ent" if name == "bank" else f"{name}-conflict.json")
            question = ESC / f"{name}.json"
            claim = [] if name == "bank" else ["--claim", "conflict"]
        output = folder / f"{name}.vproof"
        args = ["--expect", question, "--json", *claim]
        issued = decode(subprocess.check_output(
            [CLI, "project" if project else "verify", source, "--bundle", output, *args], timeout=300))
        require(issued["approved"] and digest(output.read_bytes()) == pins.pop(output.name), "packet differs")
        received = decode(subprocess.check_output(
            [CLI, "audit-project" if project else "audit", output, "--source", source, *args], timeout=300))
        require(received["approved"] and received["status"] == "AUDITED", "receipt")
        print(output.name, received["status"], received["bundle_sha256"])
    require(not pins, "unissued packets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path)
    parser.add_argument("--exchange", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        readouts(args.tables, folder)
        challenge(folder)
        with TemporaryDirectory() as workspace:
            connect(Path(workspace))
        if args.exchange:
            exchange(folder)


if __name__ == "__main__":
    main()
