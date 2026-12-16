"""Compare the language with enumeration under one missing bit or a fixed layout."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
from handoff import check
from check import require
from project_files import PROJECT, ROOTS, Project, Selection
from project_packet import for_audit, pack
from projects import Submission, run
from replay import Review, ReviewError, Workspace, installation

TOKEN = b"b'B'".ljust(7, b"\0")
VARIANTS = (("base", "Original", "Bank"), ("one", "Reverse", "BitOrder"), ("two", "Fold", "CaseLoss"))


@dataclass(frozen=True)
class Reader:
    name: str
    mask: bytes
    retained: bytes
    first: int
    second: int
    answer: int | None      # None asks for a conflict.
    wrong: int | None


def groups(data, mask):
    """Partition input indices by the visible token bytes. Ignore the value slot."""
    result = {}
    for i in range(256):
        token = data[8*i+1:8*i+8]
        key = bytes(a & b for a, b in zip(token, mask, strict=True))
        result.setdefault(key, []).append(i)
    return result


def questions(data):
    require(data[8*66+1:8*66+8] == TOKEN, "control token")
    for bit in [None, *range(56)]:
        mask = bytearray(b"\xff" * 7)
        if bit is not None:
            mask[bit // 8] ^= 1 << (bit % 8)
        retained = bytes(a & b for a, b in zip(TOKEN, mask, strict=True))
        fits = groups(data, mask)[retained]
        rival = next((i for i in fits if i >> 5 != 66 >> 5), None)
        name = "All" if bit is None else f"Bit{bit}"
        if rival is None:
            # Repeating the matching input cannot establish a conflict.
            yield bit, Reader(name, bytes(mask), retained, 66, 66, 64, None)
        else:
            yield bit, Reader(name, bytes(mask), retained, 66, rival, None, 64)


def smallest_mask(*tables):
    """Hit every cross-bank difference. Drop supersets after each constraint."""
    requirements = set()
    for data in tables:
        tokens = [int.from_bytes(data[i+1:i+8], "little") for i in range(0, len(data), 8)]
        requirements.update(x ^ y for i, x in enumerate(tokens)
                            for j, y in enumerate(tokens[:i]) if i >> 5 != j >> 5)
    require(0 not in requirements, "identical tokens in different banks")
    choices = {0}
    for diff in sorted(requirements, key=lambda k: (k.bit_count(), k)):
        missing = {mask for mask in choices if not mask & diff}
        if not missing:
            continue
        bits = [1 << k for k in range(56) if diff & (1 << k)]
        extended = (choices - missing) | {mask | bit for mask in missing for bit in bits}
        choices = {m for m in extended if not any(x != m and x & m == x for x in extended)}
    return min(choices, key=lambda m: (m.bit_count(), m)).to_bytes(7, "little")


def layout(first, second):
    """Same stored positions, separate answers for the two known writers."""
    mask = smallest_mask(first, second)
    require(mask.hex() == "0000670e1f1700", "different minimum layout")
    left, right = groups(first, mask), groups(second, mask)
    require(len(left) == 169 and left.keys() == right.keys(), "different observations")

    def bank(indices):
        answer, = {i & 224 for i in indices}
        return answer

    changed = sum(bank(left[k]) != bank(right[k]) for k in left)
    require(changed == 149, "different change count")
    for source, other in ((left, right), (right, left)):
        rows = []
        for n, value in enumerate(sorted(source)):
            i = source[value][0]
            answer, alternate = bank(source[value]), bank(other[value])
            # Try the other writer's answer wherever it differs. Force a
            # different bank for the twenty observations where they agree.
            wrong = alternate if answer != alternate else answer ^ 32
            rows.append(Reader(f"Reading{n}", mask, value, i, i, answer, wrong))
        yield rows


def prepare(folder, provider, template, rows, opposite, review):
    """One provider and at most fifteen ordinary source and question pairs."""
    folder.mkdir()
    source = (ROOT / f"contracts/literals/{provider}.ent").read_bytes()
    (folder / f"{provider}.ent").write_bytes(source)
    modules = [dict(name=provider, exports=["correct"])]
    roots = []
    for row in rows:
        name = row.name
        modules.append(dict(name=name, exports=[]))
        roots.append(dict(module=name, contract="bank"))
        answer = row.wrong if opposite else row.answer
        conflict = answer is None
        mask, retained = row.mask.hex(), row.retained.hex()
        goal = dict(template, mask=mask, retained=retained, answer="conflict" if conflict else answer)
        (folder / f"{name}.json").write_text(json.dumps(goal))
        claim = "conflict" if conflict else f"unique {answer}"
        rule = "refute" if conflict else "recover"
        witness = f"{row.first} {row.second}" if conflict else str(row.first)
        (folder / f"{name}.ent").write_text(f"""module {name};
import codebook;
contract bank = {claim} under 224 at 811;
filter archive mask {mask} value {retained} {{
  witness {witness};
}}
claim spelling using borrow({provider}, correct, archive);
compose result using {rule}(spelling);
conclude result;
""")
    selection = dict(format=ROOTS, profile="codebook", modules=[m["name"] for m in modules], roots=roots)
    (folder / "roots.json").write_text(json.dumps(selection))
    (folder / "project.json").write_text(json.dumps(dict(format=PROJECT, modules=modules)))
    selected = Selection.read(folder / "roots.json", review)
    return Submission(selected, Project.read(folder / "project.json", selected))


def compare(issuer, recipient, good, bad):
    (yes, _), (no, _) = run(issuer, [good, bad])
    require(yes["approved"] and not no["approved"], "different conclusion")
    provider, *readers = no["modules"]
    require(provider["report"]["code"] == 0 and len(readers) == len(good.selected.roots),
            "lost provider or reader")
    for row in readers:
        report = row["report"]
        require(report["code"] == 1 and report["checked"] == ["Conforms at 811, width 7"] and
                report["reason"] in ("incompatible witness or reading fails on a compatible input",
                                     "expected two compatible inputs with different readings"),
                "expected reader refusal")
    try:
        pack(bad.selected, bad.project, no)
    except ReviewError:
        pass
    else:
        raise AssertionError("issued a failed graph")
    data = pack(good.selected, good.project, yes)
    project = for_audit(data, recipient.review, good.selected, None)
    (again, _), = run(recipient, [Submission(good.selected, project)], share=False)
    require(data == pack(good.selected, project, again), "different isolated replay")


def trials(tables, fixed):
    def data(case):
        return (tables / (case + ".bin")).read_bytes()

    if fixed:
        readers = layout(data("base"), data("one"))
        yield from zip(VARIANTS[:2], readers, strict=True)
        return
    for variant in VARIANTS:
        case = variant[0]
        trial = list(questions(data(case)))
        losses = [bit for bit, row in trial if row.answer is None]
        require(losses == {"base": [21], "one": [16, 17, 18], "two": [None, *range(56)]}[case],
                f"{case} changed losses")
        yield variant, [row for _, row in trial]


def study(tables, home, fixed):
    check(tables)
    review = Review.load()
    tools = installation(None, review)
    (home / "issue").mkdir()
    (home / "audit").mkdir()
    issuer = Workspace(review, home / "issue", installed=tools)
    recipient = Workspace(review, home / "audit", installed=tools)
    total = packets = 0
    for (case, provider, example), rows in trials(tables, fixed):
        template = json.loads((ROOT / f"goals/literals/{example}.json").read_bytes())
        for start in range(0, len(rows), 15):
            batch = rows[start:start+15]
            good = prepare(home / f"{case}-{start}", provider, template, batch, False, review)
            bad = prepare(home / f"{case}-{start}-opposite", provider, template, batch, True, review)
            compare(issuer, recipient, good, bad)
            packets += 1
            total += len(batch)
        lost = sum(row.answer is None for row in rows)
        print(f"{case} recoveries={len(rows) - lost} conflicts={lost}")
    require((total, packets) == ((338, 24) if fixed else (171, 12)), "reader coverage")
    if fixed:
        print("169 retained values per writer, 149 changed banks")
    print(f"{total} reader proofs, {total} opposite requests refused, {packets} packets independently replayed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="fresh --emit directory from check.py")
    parser.add_argument("--layout", action="store_true", help="check every attainable 17-bit reading")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        study(args.tables, Path(tmp), args.layout)
