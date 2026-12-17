"""Compare closed kernel reductions with the soundness closure included."""
import argparse
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
from algebra import total
from controls import require
from replay import Review, Workspace, call, installation


def fixture(n, m, k):
    take = Random(n*10000 + m*100 + k).getrandbits
    w = take(n)
    a = [1 << (n-1)] + [take(n) for _ in range(m-1)]
    b = [(mask & w).bit_count() % 2 for mask in a]
    mix = [take(m) | 1 for _ in range(k)]
    f = [total(a, row) for row in mix]
    shift = [take(1) for _ in mix]
    answer = [total(b, h) ^ u for h, u in zip(mix, shift, strict=True)]

    def bits(rows, width=1):
        return sum(x << (width*i) for i, x in enumerate(rows))

    inputs = [m, n, k, bits(a, n), bits(b), bits(f, n), bits(shift), 1, w, bits(mix, m), bits(answer)]
    yield "valid", inputs
    for name, pos, flag in (("branch", 7, 1), ("witness", 8, 1 << (n-1)), ("mix", 9, 1),
                            ("right", 4, 1), ("answer", 10, 1)):
        bad = list(inputs)
        bad[pos] ^= flag
        yield name, bad


def cases():
    for shape in ((1, 1, 1), (12, 8, 4), (32, 16, 16)):
        for label, data in fixture(*shape):
            for order in (0, 1):
                yield label, data, order


def benchmark(output):
    review = Review.load()
    with TemporaryDirectory() as tmp, output.open("x") as log:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        ws.stage("audit.Kernel")
        ws.stage("library.binary.Decision")
        names = ("maintenance.Range", "handoff.Packed", "handoff.Fixtures")
        ws.compile({f"experiments.{key}":
                    (ROOT / "experiments" / (key.replace(".", "/") + ".lean")).read_bytes()
                    for key in names}, main=None)
        for label, data, order in cases():
            print(label, data[:3], order, flush=True)
            raw = call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                        HERE / "Rows.lean", str(order), str(int(label == "valid")), *map(str, data)],
                       ws.work, ws.env)
            results = []
            for line in raw.decode().splitlines():
                packed, count, replay, term = line.split()
                require(packed in ("true", "false"), "kernel measurement")
                results.append(dict(packed=packed == "true", declarations=int(count),
                                    replay_ns=int(replay), term_ns=int(term)))
            print(json.dumps(dict(label=label, inputs=data, order=order, samples=results)),
                  file=log, flush=True)


def report(path):
    sizes, totals = {}, {}
    rows = path.read_text().splitlines()
    for line, (label, inputs, order) in zip(rows, cases(), strict=True):
        event = json.loads(line)
        require(event["label"] == label and event["inputs"] == inputs and event["order"] == order,
                "fixture changed")
        for index, sample in zip((order, 1-order), event["samples"], strict=True):
            require(sample["packed"] is bool(index), "unexpected order")
            count = sample["declarations"]
            require(count == sizes.setdefault(index, count) and count > 0, "dependency count changed")
            key = inputs[1], ("valid" if label == "valid" else "refusal"), index
            total = totals.setdefault(key, [0, 0, 0])
            total[0] += 1
            for j, name in enumerate(("replay_ns", "term_ns"), 1):
                value = sample[name]
                require(type(value) is int and value > 0, "elapsed time")
                total[j] += value
    print("width kind packed declarations count mean_replay_ms mean_term_ms")
    for (n, kind, i), (count, replay, term) in totals.items():
        print(n, kind, i, sizes[i], count, *(round(v/count/1e6, 3) for v in (replay, term)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, nargs="?", default=HERE / "rows.jsonl")
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    if args.collect:
        benchmark(args.record)
    report(args.record)
