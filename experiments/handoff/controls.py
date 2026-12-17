"""Independent finite controls for the four disclosed edits. No search service."""
from collections import Counter
from itertools import combinations, zip_longest
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = HERE.parent / "application"
PILOT = HERE.parent / "maintenance"
sys.path[:0] = [str(ROOT / "tests"), str(APP), str(ROOT / "tools")]
from observation_oracle import project, worlds
from records import read
from goals import Goal, decode
from pair import compare
from replay import digest


def require(ok, message):
    if not ok:
        raise ValueError(message)


def solution(domain, arm, case):
    name = "pair.json" if case == "two" else "Study.lean" if arm == "lean" else "proof.ent"
    return APP / "submissions" / f"{domain}-{arm}-{case}" / name


def single(goal):
    branch, = goal.description["branches"]
    return branch


def table(goal):
    return {word: answer for word, _, answer in worlds(single(goal))}


def first(old, new):
    def rows(g):
        branch = single(g)
        return zip(branch["equations"], branch["rhs"], strict=True)
    return next((i for i, (x, y) in enumerate(zip_longest(rows(old), rows(new))) if x != y), None)


def combinations_used(source, arm):
    # Only these reviewed example proofs. Validate them separately in the kernel.
    if arm == "ent":
        return [int(x[::-1], 2) for x in re.findall(rb"\bmix ([01]+);", source)]
    body, = re.findall(rb": Witness :=\s*[^[]*\[([^]]+)\]", source)
    return [int(x.strip(), 0) for x in body.split(b",")]


def trace(old, current, weights, left, right, outputs):
    branch, other = map(single, (old, current))
    require(all(branch[k] == other[k] for k in ("id", "inputs", "project", "observe")),
            "no shared linear reading")
    require(len(weights) == len(outputs[0]), "different number of outputs")
    trace_rows = []
    for i, (a, b) in enumerate(zip(*outputs, strict=True)):
        if a == b:
            continue
        support = [j for j, row in enumerate(branch["equations"])
                   if weights[i] >> j & 1 and project([row], "0", left) != project([row], "0", right)]
        require(len(support) % 2 == 1, "missing support")
        trace_rows.append([i, support])
    return trace_rows


def diagnose(old, current, source, arm, pair):
    inputs = table(current)
    previous = table(old)
    require(previous and set(previous.values()) == {old.description["answer"]}, "invalid base")
    require(current.description["answer"] == old.description["answer"], "new answer")
    change = first(old, current)
    lost = []
    if pair is None:
        require(inputs and set(inputs.values()) == {current.description["answer"]}, "invalid repair")
    else:
        outputs = compare(current, pair)
        x, y = (pair[name]["bits"] for name in ("left", "right"))
        require(outputs == (inputs[x], inputs[y]), "wrong output")
        lost = trace(old, current, combinations_used(source, arm), x, y, outputs)
    return dict(first=change, possible=dict(Counter(inputs.values())), lost=lost)


def controls():
    results = []
    for domain, index, bit, count in (("join", 6, 2, 256), ("registry", 4, 0, 4)):
        old, current = [Goal.from_file((APP / domain / rev / "goal.json").read_bytes())
                        for rev in ("base", "two")]
        require(first(old, current) == index, "different first change")
        inputs = table(current)
        for arm in ("ent", "lean"):
            source = solution(domain, arm, "base").read_bytes()
            weights = combinations_used(source, arm)
            actual = Counter()
            for x, y in combinations(inputs, 2):
                if inputs[x] != inputs[y]:
                    lost = trace(old, current, weights, x, y, (inputs[x], inputs[y]))
                    require(lost == [[bit, [index]]], "different prior premise")
                    actual[index] += 1
            require(actual == {index: count}, "different number of conflicts")
            raw = solution(domain, arm, "two").read_bytes()
            pair = decode(raw)
            for row in (index, index + 1):
                result = diagnose(old, current, source, arm, pair)
                explanation = [[bit, [row]]]
                require((result["lost"] == explanation) == (row == index), "diagnosis control")
                results.append(dict(domain=domain, arm=arm, old=digest(source), goal=current.identity,
                                    pair=digest(raw), claim=explanation, conflict=True,
                                    explained=result["lost"] == explanation))
    for pack, case, row in (("north", "y", 6), ("south", "x", 5)):
        folder = PILOT / pack / "literal"
        source = PILOT / "submissions" / pack / "literal/GE"
        old, current = [Goal.from_file((folder / rev / "goal.json").read_bytes()) for rev in ("base", case)]
        result = diagnose(old, current, (source / "base.ent").read_bytes(), "ent",
                          decode((source / f"{case}.json").read_bytes()))
        require(result["first"] == 0 and result["lost"] == [[0, [row]]], "pilot dependencies")
    return results


def check_capture(domain, case, data, question):
    tables, original = read(domain)
    require(data == tables[case], "changed measured bytes")
    n = single(question)["inputs"]
    if domain == "join":
        retained = bytes.fromhex(original[case]["captured"]["output"])
        selected = {i: format(i % 16, "04b")[::-1] for i in range(4096)
                    if data[2*i:2*i+2] == retained}
    else:
        spec = decode((APP / domain / "negative.json").read_bytes())
        mask, retained = (bytes.fromhex(spec[k]) for k in ("mask", "retained"))
        selected = {i: format(i >> 5, "03b")[::-1] for i in range(256)
                    if bytes(a & b for a, b in zip(data[8*i+1:8*i+8], mask, strict=True)) == retained}
    require({format(i, f"0{n}b")[::-1]: y for i, y in selected.items()} == table(question),
            "question does not describe the measured inputs")
    return dict(table=digest(data), rows=2**n, matches=len(selected))


if __name__ == "__main__":
    print(json.dumps(controls(), sort_keys=True))
