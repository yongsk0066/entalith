"""Time construction only, with common final checks and a conflict after a failed solve."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re
from statistics import median
import sys
from time import process_time_ns, monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from controls import APP, Goal, require, single, solution, table
from rebuild import STRATEGIES, construct
from repair.obstruction import propose


REPEAT = 24
ORDERS = (0, 1, 5, 2, 4, 3)


def example(domain, case):
    def read(label):
        return Goal.from_file((APP / domain / label / "goal.json").read_bytes())

    old, current = read("base"), read(case)
    previous, now = single(old), single(current)
    answer = current.description["answer"]
    source = solution(domain, "ent", "base").read_text("ascii")
    prior = re.search(r"witness ([01]+);", source)[1], re.findall(r"mix ([01]+);", source)
    require(old.description["answer"] == answer, "different question")
    expected = table(current)

    def attempt(method):
        try:
            return construct(previous, now, answer, prior, method)
        except ValueError as error:
            if not str(error).startswith("Feasible input "):
                raise
            return propose(current)

    def check(result):
        if isinstance(result, dict):
            require(case == "two" and result["kind"] == "conflict", result)
            a, b = result["samples"]
            require(expected[a["input"]] == a["reading"] != b["reading"] == expected[b["input"]], result)
            return result
        require(case == "one" and result.word in expected and set(expected.values()) == {answer}
                and len(result.mix) == len(answer) and result.fallback is None, result)
        return asdict(result)

    return attempt, check


def collect():
    for domain in ("join", "registry"):
        for case in ("one", "two"):
            attempt, check = example(domain, case)
            results = {m: check(attempt(m)) for m in STRATEGIES}
            batches = []
            for turn in range(12):
                cpu, wall = {}, {}
                for j in ORDERS:
                    method = STRATEGIES[(j+turn) % len(STRATEGIES)]
                    begin, start = monotonic_ns(), process_time_ns()
                    made = [attempt(method) for _ in range(REPEAT)]
                    cpu[method] = process_time_ns()-start
                    wall[method] = monotonic_ns()-begin
                    require(all(check(x) == results[method] for x in made), "inconsistent evidence")
                batches.append([list(map(cost.__getitem__, STRATEGIES)) for cost in (cpu, wall)])
            yield dict(domain=domain, case=case, methods=STRATEGIES, repeat=REPEAT,
                       witnesses=results, batches=batches)


def report(path):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    cases = [(d, c) for d in ("join", "registry") for c in ("one", "two")]
    print("Median per attempt in microseconds", *STRATEGIES)
    for record, (d, c) in zip(records, cases, strict=True):
        attempt, check = example(d, c)
        expected = {m: check(attempt(m)) for m in STRATEGIES}
        require((d, c) == (record["domain"], record["case"]) and record["repeat"] == REPEAT
                and record["methods"] == list(STRATEGIES)
                and record["witnesses"] == json.loads(json.dumps(expected)), "changed result")
        batches = record["batches"]
        require(len(batches) == 12 and all(len(b) == 2 for b in batches), "batch count")
        for i, name in enumerate(("cpu", "wall")):
            times = [b[i] for b in batches]
            require(all(len(t) == len(STRATEGIES) and all(type(n) is int and n > 0 for n in t)
                        for t in times), "invalid timing")
            print(d, c, name, *[round(median(col)/REPEAT/1000, 1) for col in zip(*times, strict=True)])
        if c == "one":
            print({m: info["route"] for m, info in expected.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, nargs="?", default=HERE / "strategies.jsonl")
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    if args.collect:
        with args.record.open("x") as out:
            for item in collect():
                print(json.dumps(item, separators=(",", ":")), file=out, flush=True)
    report(args.record)
