"""What if selected earlier equations also held? Never modify the application question."""
from __future__ import annotations

import argparse
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT / "tests")]
from design import TASKS, read, verify
from evidence import Packet, Submission, pack, run
from goals import Goal, canonical
from meter import require
from observation_oracle import project, unsolved, worlds
from pilot import cell
from replay import Review, ReviewError
from reproduce import audit, workspace


def classify(n, records):
    """One bit for each earlier row occurrence. A set bit means that the row fails."""
    good = {mask for mask, correct in records if correct}
    bad = {mask for mask, correct in records if not correct}
    subsets = range(1 << n)
    enough, minima = set(), set()
    empty = 0
    for chosen in subsets:
        observed = {ok for mask, ok in records if not mask & chosen}
        enough_now = observed == {True}
        empty += not observed
        live = any(not mask & chosen for mask, _ in records)
        blocks = all(mask & chosen for mask in bad)
        require(enough_now == (live and blocks), "existence plus exclusion")
        if enough_now:
            enough.add(chosen)
            private = all(any((mask & chosen) == (1 << i) for mask in bad)
                          for i in range(n) if chosen & (1 << i))
            # Every proper subset has already been visited.
            smaller = any(other != chosen and (other & chosen) == other for other in enough)
            require(private != smaller, "inclusion minimality")
            if private:
                minima.add(chosen)
    for available in subsets:
        direct = any((chosen & available) == chosen for chosen in enough)
        possible = any(all(available & ~x & y for y in bad) for x in good)
        require(direct == possible, "selection with a common surviving witness")
    return len(enough), empty, sorted(minima)


def controls():
    count = 0
    for size in range(4):
        for rows in product(product(range(8), (False, True)), repeat=size):
            classify(3, rows)
            count += 1
    require(count == 4369, "tiny controls")
    # Each rival can be excluded separately, but these exclusions have
    # incompatible witnesses. Taking all the tests leaves nothing.
    require(classify(2, [(1, True), (2, True), (1, False), (2, False)]) == (0, 1, []),
            "mixed witnesses")
    # One test alone suffices. Another inclusion-minimal choice needs two.
    require(classify(3, [(0, True), (3, False), (5, False)])[2] == [1, 6], "two sizes")
    # No shared witness with the full old model. One premise still suffices.
    require(classify(2, [(1, True), (2, False)]) == (1, 1, [2]), "disjoint domains")


def question(current, earlier, added):
    branch, = current["branches"]
    amended = dict(branch, equations=branch["equations"] + [earlier["equations"][j] for j in added],
                   rhs=branch["rhs"] + "".join(earlier["rhs"][j] for j in added))
    target = dict(current, branches=[amended])
    text = unsolved(target).replace("compose result using agree over branches;",
                                    "claim fixed using infer(alt0);\n"
                                    "bridge seen using observe(fixed);\n"
                                    "compose result using agree(seen);")
    return Submission(Goal.from_file(canonical(target)), text)


def table():
    lines = [cell("Task", "Edit", "Inputs", "Rivals", "Subsets", "Empty", "Sufficient", "Minimal choices"),
             cell("---", "---", "---:", "---:", "---:", "---:", "---:", "---")]
    examples = []
    for label in sorted(TASKS):
        old, = read(f"{label}/base/goal.json")["branches"]
        n = len(old["rhs"])
        for step in ("x", "y"):
            current = read(f"{label}/{step}/goal.json")
            branch, = current["branches"]
            require(all(branch[k] == old[k] for k in ("inputs", "id")), "different coordinates")
            records = []
            for word, _, reading in worlds(branch):
                residual = project(old["equations"], old["rhs"], word)
                records.append((int(residual[::-1], 2), reading == current["answer"]))
            enough, empty, minima = classify(n, records)
            rivals = sum(not ok for _, ok in records)
            options = []
            for choice in minima:
                indices = [i for i in range(n) if choice & (1 << i)]
                options.append("{" + ", ".join(map(str, indices)) + "}" if indices else "∅")
                if indices:
                    actual = Goal.from_file(canonical(current))
                    extra = question(current, old, indices)
                    require(actual.identity != extra.goal.identity and rivals, "no separate question")
                    examples.append((actual, extra))
            lines.append(cell(label, step, len(records), rivals, 1 << n, empty, enough,
                              " or ".join(options) or "none"))
    require(len(examples) == 10, "expected ten proper restrictions")
    return "\n".join(lines), examples


def replay(examples):
    review, packets = Review.load(), []
    with workspace(review) as ws:
        for i in range(0, len(examples), 8):
            group = examples[i:i+8]
            accepted = run(ws, [proof for _, proof in group])
            rejected = run(ws, [Submission(actual, proof.source) for actual, proof in group])
            for (actual, proof), yes, no in zip(group, accepted, rejected, strict=True):
                require(yes["approved"] and not no["approved"] and no["code"] == 1
                        and "equation row count" in no["reason"], (yes.get("reason"), no.get("reason")))
                data = pack(proof, yes)
                try:
                    Packet.read(review, actual, data)
                except ReviewError as exc:
                    require("goal" in str(exc), exc)
                else:
                    raise AssertionError("accepted an extra assumption")
                packets.append((proof, data))
    with workspace(review) as ws:
        audit(ws, packets)
    print("10 stricter questions audited, 10 sources and 10 packets refused on the original questions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    verify()
    controls()
    report, cases = table()
    if args.check:
        require(report in (HERE / "DIAGNOSIS.md").read_text(), "refresh extra premise table")
    print(report, flush=True)
    if args.replay:
        replay(cases)
