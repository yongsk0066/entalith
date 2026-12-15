"""Replay each matched input in four ways, using independent engine returns as truth."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import itertools
import json
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(HERE.parent / "editor")]
from reference import cli
from evidence import Submission, pack, run
from goals import Goal, canonical
from replay import Review, Workspace, digest, installation

SOURCES = ROOT / "contracts/sampling"
GOAL = ROOT / "goals/sampling/reader.json"
ROUTES = ("complete", "direct", "symmetric", "directed")
BATCH = 15


def require(test, detail):
    if not test:
        raise ValueError(detail)


def change(s, before, after):
    require(s.count(before) == 1, before)
    return s.replace(before, after)


def cases(engine: Path):
    reference = json.loads((engine / "oracle.json").read_bytes())
    values = reference["values"]
    require(len(values) == 65536 and all(type(v) is int and v == ((x+y+1)//2)*2
            for (x, y), v in zip(itertools.product(range(256), repeat=2), values, strict=True)),
            "oracle differs from rounded mean")
    image = (engine / "pair_mean.wasm").read_bytes()
    sources = {k: (SOURCES / (k + ".ent")).read_text() for k in ("early", "complete", "direct")}
    # Each case varies the same world in a single captured goal.
    base_goal = json.loads(GOAL.read_bytes())
    lo, hi = base_goal["observed"]

    def hit(w):
        a, b = w["taps"]
        return lo <= values[256*a+b] <= hi

    def retain(w, down):
        ideal = sum(w["ideal"])
        # Enumerate the ABI values independently of the proved
        # greatest-multiple test. The fixed band is a single even code.
        return any(v % 2 == 0 and ideal-down <= 4*v <= ideal+6 for v in range(lo, hi+1))

    cases = []
    for x, y, i, j in itertools.product(range(8, 13), range(8, 13), range(-1, 2), range(-1, 2)):
        u, v = 4*x+i, 4*y+j
        obj = deepcopy(base_goal)
        obj["worlds"][2].update(taps=[x, y], ideal=[u, v])
        goal = Goal(obj)
        first, twin, other = obj["worlds"]
        require(hit(first) and hit(twin) and first["byte"] == twin["byte"] == "00", "lower witness")
        truth = {w["byte"] for w in obj["worlds"] if hit(w)} == {"00"}
        upper = [w for w in (twin, other) if hit(w)]
        exact = all(w["byte"] == first["byte"] for w in upper)
        require(truth == exact, "same-witness exact control")
        fixed = {}
        for mode in ROUTES:
            template = sources[mode if mode in sources else "early"]
            src = change(template, "12 12 ideal 48 48", f"{x} {y} ideal {u} {v}")
            expected = "ACCEPTED" if truth else "REJECTED"
            if mode == "complete" and hit(other):
                src = change(src, "prune 6 at 17 owner 9 head 3;",
                             f"witness 6 at 17 owner 9 head 3 returned {values[256*x+y]};")
            elif mode in ("symmetric", "directed"):
                down = 6 if mode == "symmetric" else 2
                keep = [w["id"] for w in (twin, other) if retain(w, down)]
                require(keep in ([2], [2, 3]), "expected the twin to survive")
                src = change(src, "using symmetric {", f"using {mode} {{")
                src = change(src, "keep 2;", "keep " + " ".join(map(str, keep)) + ";")
                expected = "OPEN" if 3 in keep else "ACCEPTED"
            fixed[mode] = (Submission(goal, src, image), expected)
        cases.append((truth, exact, fixed))
    require(len({r["direct"][0].goal.identity for _, _, r in cases}) == 225, "distinct cases")
    # Explain the remaining misses on this grid. Check the two endpoint
    # classes separately from checking each report against its prediction.
    edges = Counter()
    for truth, _, rows in cases:
        item, predicted = rows["directed"]
        if truth and predicted == "OPEN":
            rival = item.goal.description["worlds"][2]
            edges[sum(rival["taps"]), sum(rival["ideal"])] += 1
    require(edges == {(18, 74): 3, (21, 82): 4}, "directional endpoint controls")
    return reference["counts"], cases


def fresh(engine: Path):
    """Rotate the four routes through each position in independent CLI invocations."""
    program = engine.resolve() / "pair_mean.wasm"
    seconds = {name: [] for name in ROUTES}
    packets = {}
    expected = Goal.from_file(GOAL.read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        for i in range(len(ROUTES)):
            for mode in (*ROUTES[i:], *ROUTES[:i]):
                src = folder / f"{mode}.ent"
                packet = folder / f"{i}-{mode}.vproof"
                text = (SOURCES / ((mode if mode in ("complete", "direct") else "early") + ".ent")).read_text()
                if mode == "directed":
                    text = change(text, "using symmetric {", "using directed {")
                src.write_text(text, encoding="ascii")
                start = time.perf_counter()
                report = cli("verify", src, GOAL, artifact=program, bundle=packet)
                seconds[mode].append(round(time.perf_counter()-start, 4))
                data = packet.read_bytes()
                sha = digest(data)
                require(report["approved"] is True and report["status"] == "ACCEPTED"
                        and report["goal_sha256"] == expected.identity
                        and report["bundle_sha256"] == sha, "CLI control")
                entry = {"bytes": len(data), "sha256": sha}
                require(packets.setdefault(mode, entry) == entry, "CLI packet changed")
            print(f"CLI rotation {i+1}/{len(ROUTES)}", flush=True)
    return packets, seconds


def measure(engine: Path, folder: Path):
    counts, matrix = cases(engine)
    review = Review.load()
    start = time.perf_counter()
    ws = Workspace(review, folder, installed=installation(None, review))
    ws.stage("language.Main", main=True)
    setup = time.perf_counter() - start
    data, times = {}, {}
    for mode in ROUTES:
        data[mode] = dict(correct=0, false=0, missed=0, open=0, rejected=0, unsupported=0)
        times[mode] = []
    costs = {k: [] for k in ROUTES}
    records = {k: [] for k in ROUTES}
    statement = None
    for ix in range(0, len(matrix), BATCH):
        group = matrix[ix:ix+BATCH]
        # Rotate starting order so one method does not always pay the first startup.
        for j in range(len(ROUTES)):
            mode = ROUTES[(j+ix//BATCH) % len(ROUTES)]
            items = [rows[mode][0] for _, _, rows in group]
            start = time.perf_counter()
            reports = run(ws, items)
            times[mode].append(round(time.perf_counter()-start, 4))
            for item, report, (truth, _, entries) in zip(items, reports, group, strict=True):
                status = report["status"]
                require(status == entries[mode][1], (mode, item.goal.identity, status, report.get("reason")))
                require(report["goal_sha256"] == item.goal.identity and
                        report["approved"] is (status == "ACCEPTED"), "stale input")
                require(set(report["axioms"]) == {"propext", "Quot.sound"}, "axioms")
                if statement is None:
                    statement = report["statement"]
                require(statement == report["statement"], "statement dependencies differ")
                view = report["sampling"]
                spent = None
                if mode != "direct":
                    state = view["final"]
                    spent = view["charges"]
                    require(view["route"] == "scheduled" and view["budget"] == 6
                            and spent == 6 - state["credits"], "reservation accounting")
                    require(state["lease"] is None and spent == state["completed"] + state["cancelled"]
                            and state["cancelled"] == 1, "charges")
                    require(spent == (6 if mode == "complete" else 4), "work amount")
                    if mode == "complete":
                        require(not state["pending"], "unexplored region")
                    else:
                        require(state["seen"] == [1] and state["pending"] ==
                                ([[2]] if status == "ACCEPTED" else [[2, 3]]), "wrong frontier")
                else:
                    require(view["route"] == "direct" and view["charges"] is None and view["budget"] == 6
                            and view["final"] is None and not view["records"], "direct route scheduled work")
                expected_depth = (2 if mode == "direct" else 4) - int(not report["approved"])
                require(len(report["checked"]) == expected_depth, "wrong failing premise")
                if status == "OPEN":
                    require("pending candidate 3" in report["reason"], "wrong uncertainty")
                row = data[mode]
                row["correct"] += int(report["approved"] and truth)
                row["false"] += int(report["approved"] and not truth)
                row["missed"] += int(not report["approved"] and truth)
                row["open"] += int(status == "OPEN")
                row["rejected"] += int(status == "REJECTED")
                row["unsupported"] += int(status == "INVALID")
                size = len(pack(item, report)) if report["approved"] else None
                costs[mode].append((len(item.source), spent, size))
                records[mode].append([item.goal.identity, report["inputs_sha256"], status, truth,
                                      report["checked"], digest(canonical(report))])
        print(f"{ix+len(group)}/{len(matrix)} inputs × {len(ROUTES)} routes", flush=True)
    for mode in ROUTES:
        lengths, spent, packets = zip(*costs[mode], strict=True)
        require(len(set(spent)) == 1 and data[mode]["false"] == 0, "unsafe or inconsistent work")
        data[mode].update(source_bytes=[min(lengths),max(lengths)], credits=spent[0],
                          median_packet=statistics.median(x for x in packets if x is not None),
                          records_sha256=digest(canonical(records[mode])))
    packets, cold = fresh(engine)
    return dict(review=review.identity, tests=len(matrix), engine=counts, batch=BATCH, packets=packets,
                truth=sum(t for t, _, _ in matrix), exact_upper=sum(e for _, e, _ in matrix),
                routes=data, measurement=dict(host=platform.system(), arch=platform.machine(),
                python=platform.python_version(), setup_seconds=round(setup,4), seconds=times, fresh=cold))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("engine", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--check", action="store_true", help="compare all deterministic fields")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        data = measure(args.engine, Path(tmp))
    with args.output.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    if args.check:
        saved = json.loads((HERE / "results.json").read_bytes())
        require(canonical(dict(saved, measurement=None)) == canonical(dict(data, measurement=None)),
                "precision results changed")
    print(json.dumps(data["routes"], indent=2))


if __name__ == "__main__":
    main()
