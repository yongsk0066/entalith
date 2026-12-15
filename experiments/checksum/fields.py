"""Compare two ways of proving the same fields after losing each checksum bit."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import DRIVER, GOAL, HERE, TAG, cli, enumerate_records, require

FIELDS = HERE / "fields"
# Field position in the first payload byte and fixed XOR of the 16 checksum rows.
READERS = {"High": (7, 0x9159), "Bit4": (4, 0x280B)}


def bits(n, width):
    return f"{n:0{width}b}"[::-1]


def assignments():
    """Evaluate the questions directly against a complete stream of CRCs."""
    stream = enumerate_records(json.loads(GOAL.read_bytes()))
    targets = {name: json.loads((FIELDS / "goals" / f"{name}.json").read_bytes())
               for name in READERS}
    data = targets["High"]["branches"][0]
    rows = [int(s[::-1], 2) for s in data["equations"]]
    constant = TAG ^ int(data["rhs"][::-1], 2)
    for name, (position, _) in READERS.items():
        goal = targets[name]
        expected = dict(id=1, inputs=17, equations=data["equations"], rhs=data["rhs"],
                        project=[bits(128, 17), bits(16, 17)], offset="00",
                        observe=["10" if position == 7 else "01"], bias="0")
        require(goal["branches"] == [expected] and len(rows) == 16 and goal["epoch"] == 1, name)
        require(goal["answer"] == str((0xA5 >> position) & 1), name)
    # The low 16 input bits encode the payload. Bit 16 selects the header.
    groups = {1 << i: [] for i in range(16)}
    groups[0] = []
    for word in range(1 << 17):
        actual = int.from_bytes(stream[2*word:2*word+2], "little")
        predicted = sum(((word & row).bit_count() % 2) << i for i, row in enumerate(rows))
        require(predicted ^ constant == actual, word)
        if actual ^ TAG in groups:
            groups[actual ^ TAG].append(word)
    require(groups[0] == [0x18A5, 0xC0C4], "original words")
    require(groups[1 << 15] == [0x11229, 0x1CA48], "two additional header B words")
    for i in range(16):
        matches = groups[0] + groups[1 << i]
        require(len(matches) == 4, i)
        yield matches


def expectations():
    for matches in assignments():
        yield {name for name, (position, _) in READERS.items()
               if len({(word >> position) & 1 for word in matches}) == 1}


def edit(base, i):
    """Remove one observation. Keep the requested outputs and the whole projection."""
    home = base / str(i)
    shutil.copytree(FIELDS, home)
    for file in (home / "proof").glob("*.ent"):
        lines = file.read_text().splitlines()
        equations = [j for j, line in enumerate(lines) if line.startswith("  equation ")]
        require(len(equations) == 16, file)
        lines.pop(equations[i])
        file.write_text("\n".join(lines) + "\n")
    for name, (position, mask) in READERS.items():
        file = home / "goals" / f"{name}.json"
        goal = json.loads(file.read_bytes())
        branch = goal["branches"][0]
        branch["equations"].pop(i)
        branch["rhs"] = branch["rhs"][:i] + branch["rhs"][i+1:]
        file.write_text(json.dumps(goal, indent=2) + "\n")
        source = (home / "proof" / f"{name}.ent").read_text()
        head, marker, _ = source.partition("claim flags using borrow")
        require(marker, name)
        mix = bits(mask, 16)
        proof = f"""certificate single for record at 1 observes {(0xA5 >> position) & 1} {{
  witness {bits(0x18A5, 17)};
  mix {mix[:i] + mix[i+1:]};
}}

claim flag using factor(single);
compose result using agree(flag);
conclude result;
"""
        (home / f"{name}.ent").write_text(head + proof)
    return home


def requests(base):
    def project(folder, bundle):
        return dict(project=str(folder / "proof/project.json"), expect=str(folder / "goals/roots.json"),
                    bundle=str(bundle))

    original = base / "original.vproof"
    yield project(FIELDS, original)
    for i in range(16):
        home = edit(base, i)
        yield dict(project(home, home / "pair.vproof"), reuse=str(original))
        for name in READERS:
            yield dict(source=str(home / f"{name}.ent"), expect=str(home / "goals" / f"{name}.json"),
                       bundle=str(home / f"{name}.vproof"))


def verify(base, audit_all):
    wanted = list(expectations())
    commands = list(requests(base))
    stream = "".join(json.dumps(c) + "\n" for c in commands).encode()
    result = subprocess.run([sys.executable, "-ISB", DRIVER, "session", "--json"], cwd=base,
                            input=stream, capture_output=True, timeout=1200)
    require(result.returncode == 1, result.stderr[-512:])
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    require(len(replies) == 49 and all(not r["closed"] for r in replies), "session")
    reports = [r["report"] for r in replies]
    require(reports[0]["approved"] and reports[0]["roots"] == list(READERS), "initial check")
    supplier = reports[0]["modules"][0]
    require(supplier["name"] == "Fields" and supplier["report"]["checked"] == ["Raw record = 10 at 1"],
            "the provider must prove just the shared projection")
    require(replies[0]["work"]["kernel"]["references"] == 2, "both consumers must import it")
    counts = Counter()
    for i, fields in enumerate(wanted):
        j = 1 + i*3
        report = reports[j]
        pair = len(fields) == 2
        require(replies[j]["work"]["recipes"] == [], "changed equations")
        require(report["approved"] == pair and report["code"] == (0 if pair else 2), report.get("reason"))
        require([m["report"]["code"] for m in report["modules"]] ==
                ([0, 0, 0] if pair else [2, 1, 1]), i)
        if not pair:
            require(report["first"]["module"] == "Fields" and
                    "not determined" in report["first"]["reason"], i)
        for offset, name in enumerate(READERS, 1):
            module, direct = report["modules"][offset], reports[j+offset]
            require(module["name"] == name and module["goal_sha256"] == direct["goal_sha256"], name)
            require(direct["approved"] == (name in fields), (i, name, direct.get("reason")))
            if name not in fields:
                require(direct["code"] == 1 and "mix does not reconstruct" in direct["reason"], name)
        old = cli(base, 1, "audit-project", commands[0]["bundle"], "--expect", commands[j]["expect"])
        require("independent root selection" in old["reason"], "old packet")
        counts[tuple(sorted(fields))] += 1
        print("Removed", i, "pair", report["status"], "individual", sorted(fields))
    require(counts == {("Bit4", "High"): 6, ("High",): 3, ("Bit4",): 5, (): 2}, counts)
    audited = 0
    for index, (cmd, report) in enumerate(zip(commands, reports, strict=True)):
        path = Path(cmd["bundle"])
        require(path.is_file() == report["approved"], path)
        if not report["approved"]:
            continue
        require(sha256(path.read_bytes()).hexdigest() == report["bundle_sha256"], path)
        # A clean recipient always checks the initial pair and the surviving
        # bit when checksum bit 15 is lost. Optionally replay all 27 packets.
        if audit_all or index in (0, 48):
            mode = "audit-project" if "project" in cmd else "audit"
            source = cmd.get("project") or cmd["source"]
            fresh = cli(base, 0, mode, path, "--expect", cmd["expect"], "--source", source)
            require(fresh["status"] == "AUDITED" and fresh["bundle_sha256"] == report["bundle_sha256"], path)
            audited += 1
    print("20 of 32 fields recoverable, 6 of 16 pairs,", audited, "fresh audits")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="new directory for all edits and packets")
    parser.add_argument("--audit-all", action="store_true", help="fresh audit of every successful handoff")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        verify(args.keep.resolve(), args.audit_all)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            verify(Path(tmp), args.audit_all)
