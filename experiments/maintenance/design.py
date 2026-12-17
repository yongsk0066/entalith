"""Verify the public commitments, counterbalanced schedule and finite reference answers."""
from __future__ import annotations

from collections import Counter
from itertools import zip_longest
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "experiments/application"
sys.path[:0] = [str(HERE), str(APP), str(ROOT / "tests")]
import commitments
from meter import require
from observation_oracle import worlds

SEAL = "b1ee2d9115a78e1eb15c531383caf0a9c84a6a498e5915d7cdc062c6ec7475dc"
ARMS = {"LX", "LG", "EX", "GE"}
TASKS = {p + "/" + a for p in ("north", "south") for a in ("join", "literal")}


def read(name):
    return json.loads((HERE / name).read_bytes())


def schedule():
    groups = read("order.json")
    require(list(groups) == ["1", "2", "3", "4"], "pair IDs")
    rows = list(groups.values())
    require({(label, arm) for group in rows for label, arm, _ in group}
            == {(label, arm) for label in TASKS for arm in ARMS}, "repeated exposure")
    for group in [*rows, *zip(*rows, strict=True)]:
        require(len(group) == 4 and {t for t, _, _ in group} == TASKS
                and {a for _, a, _ in group} == ARMS
                and sorted(edits for _, _, edits in group) == ["xy", "xy", "yx", "yx"], "order")
    for pair, blocks in groups.items():
        for block, (label, arm, edits) in enumerate(blocks, 1):
            for step in ("base", *edits):
                yield pair, block, label, arm, step


def equations(q):
    branch, = q["branches"]
    return list(zip(branch["equations"], branch["rhs"], strict=True))


def check_reference(label, controls, numbers, hashes):
    base = read(label + "/base/goal.json")
    previous = None
    for step in ("base", "x", "y"):
        key = label + "/" + step
        target = read(key + "/goal.json")
        branch, = target["branches"]
        require(branch["inputs"] == (12 if label.endswith("/join") else 8), key)
        outputs = {int(word[::-1], 2): result for word, _, result in worlds(branch)}
        require(outputs and target["answer"] in outputs.values(), key)
        if previous is None:
            previous = outputs.keys()
        present = outputs.keys()
        relation = ("same" if previous == present else "extension" if previous < present else
                    "restriction" if present < previous else "overlap" if previous & present else "disjoint")
        changed = next((i for i, (a, b) in enumerate(zip_longest(equations(base), equations(target)))
                        if a != b), None)
        counts = Counter(outputs.values())
        require(controls[step] == dict(decision="unique" if len(counts) == 1 else "conflict",
                                      first_binding="epoch" if base["epoch"] != target["epoch"] else None,
                                      first_equation=changed, assignments=sorted(outputs), relation=relation,
                                      retained=len(previous & present), readings=dict(counts)), key)
        require(numbers[key]["question"] == hashes["experiments/maintenance/" + key + "/goal.json"]
                and numbers[key]["matches"] == len(outputs)
                and numbers[key]["rows"] == 1 << branch["inputs"], key)
    require(controls["base"]["decision"] == "unique"
            and {controls[step]["decision"] for step in "xy"} == {"unique", "conflict"}, label)


def verify():
    hashes = commitments.read((HERE / "COMMITMENTS.sha256").read_bytes(), SEAL)
    passed, missing = commitments.verify(hashes)
    require(len(passed) == 52 and not missing, "commitments")
    require(len(list(schedule())) == 48, "missing rounds")
    controls, numbers = read("oracle.json"), read("numbers.json")
    require(set(controls) == TASKS and len(numbers) == 12, "incomplete controls")
    for label in sorted(TASKS):
        check_reference(label, controls[label], numbers, hashes)
    return numbers


def collect(numbers):
    """Build only the reviewed programs behind the commitments."""
    import observe
    for key, expected in numbers.items():
        materials = APP / ("join" if "/join/" in key else "registry")
        with tempfile.TemporaryDirectory() as tmp:
            measured = observe.measure(HERE / key, Path(tmp), materials)
        program = measured.pop("program")
        require(measured == expected, key)
        print(key, program, "observed", expected["rows"], "rows", expected["matches"], "matches")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", action="store_true", help="also rebuild Rust from trusted sources")
    args = p.parse_args()
    data = verify()
    print("52 commitments, 48 scheduled decisions, 12 reference tables")
    if args.collect:
        collect(data)
