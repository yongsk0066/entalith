"""Forecast per exported proof before full replay and compare against module propagation."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import replace
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "projects"))
from cases import Case, Goal, Project, canonical, cases, change, decode
from matrix import (Analyzer, Inputs, Prepared, Review, Submission, audit, build, codes, digest,
                    forecast, installation, issue, measure, packet, publish, require, run)


def split():
    """Two clients use distinct facts of a provider. Change one valid witness."""
    base = next(cases())
    b, a, s, p = base.project.sources
    branch = b[b.index("branch "):b.index("claim reading")].replace("pair id 3", "port id 4")
    b = change(b, "claim reading", branch + """certificate chosen for port at 42 gives 11 {
  witness 1000;
  mix 11;
  mix 01;
}

claim reading""")
    b = change(b, "compose display using agree(both);", """claim second using factor(chosen);
bridge other using observe(second);
compose display using agree(both, other);""")
    s = change(change(s, "pair id 3", "pair id 4"), "Board, reading", "Board, second")
    manifest = decode(base.project.manifest)
    manifest["modules"][0]["exports"].append("second")
    roots = list(base.selected.roots)
    goal = roots[1].goal.description
    goal["branches"][0]["id"] = 4
    roots[1] = replace(roots[1], goal=Goal(goal))
    selected = replace(base.selected, roots=tuple(roots))

    def case(label, text, changes, status="0000"):
        project = Project.unpack(dict(manifest=canonical(manifest).decode(), sources=[text, a, s, p]), selected)
        return Case(label, selected, project, changes, status, "")

    yield case("two exports", b, "")
    yield case("one changed witness", change(b, "witness 1000", "witness 0100"), "BS")
    yield case("two unchanged exports", change(b.replace("observe 10 xor 0", "observe 10 xor 1"),
                                               "bits 11", "bits 01"), "B")
    for old, new in (("witness 1000", "witness 0000"), ("mix 11", "mix 10"), ("bits 11", "bits 01")):
        yield case("bad " + old, change(b, old, new), "BAS", "1110")


async def predictions(group, review, prior, prepared):
    worker = Analyzer(prepared)
    results = {}
    try:
        for case in group:
            item = Inputs(review, case.selected, case.project, prior)
            ordinary = await forecast(item, worker, project_exports=False)
            exact = await forecast(item, worker)
            require(not ordinary["approved"] and not exact["approved"], "forecast supplied authority")
            if case.label == "one changed witness":
                with patch("repair.exports.digest", return_value="0"*64):
                    collision = await forecast(item, worker)
                    require(exact["predicted"] == collision["predicted"] == ["Board", "Service"],
                            "a digest collision suppressed a dependency")
            results[case.label] = (item, ordinary, exact)
    finally:
        await worker.close()
    return results


def compare(group, workspace, prior, prepared):
    plans = asyncio.run(predictions(group, workspace.review, prior, prepared))
    previous = packet.envelope(prior)["report"]
    baseline = {r["name"]: r for r in previous["modules"]}
    rows = []
    successes = []
    for start in range(0, len(group), 5):
        chunk = group[start:start+5]
        inputs = [Submission(c.selected, c.project) for c in chunk]
        shared = run(workspace, [replace(i, previous=prior) for i in inputs])
        clean = run(workspace, inputs, share=False, intern=False)
        for case, (receipt, work), (report, _) in zip(chunk, shared, clean, strict=True):
            require(canonical(report) == canonical(receipt) and codes(report) == case.codes, case.label)
            current = {m["name"]: m for m in report["modules"]}
            item, coarse, exact = plans[case.label]
            old, new = (measure(item, plan, report) for plan in (coarse, exact))
            require(not old["missed"] and not new["missed"] and not new["excess"], (case.label, new))
            require("".join(n[0] for n in new["affected"]) == case.affected, case.label)
            if case.label == "relay":
                require(any(len(e["chain"]) == 2 and e["recorded_match"]
                            for e in new["consumption"]["links"]), "missing re-export trace")
            equal = []
            for module, data in exact["modules"].items():
                for label in data.get("stable_exports", {}):
                    parent, replaced = baseline[module], current[module]
                    require(not replaced["report"]["code"] and
                            parent["export_sha256"][label] == replaced["export_sha256"][label],
                            "different export after fresh replay")
                    step, = (s for s in parent["report"]["derivation"] if s["label"] == label)
                    # Every publication has a fact. Only an inferred projection
                    # also offers a recipe to a subsequent verification.
                    for block in ("exports", "recipes"):
                        old_rows, new_rows = ([r for r in m[block] if r["label"] == label]
                                              for m in (parent, replaced))
                        count = 1 if block == "exports" or step["rule"] == "infer" else 0
                        require(len(old_rows) == count and canonical(old_rows) == canonical(new_rows),
                                (case.label, module, label, block, "different public evidence"))
                    equal.append(module + "." + label)
            rows.append(dict(edit=case.label, forecast=digest(canonical(exact)), status=codes(report),
                             affected=new["affected"], whole_module=coarse["predicted"], predicted=exact["predicted"],
                             compared=equal, recipes=work["recipes"], missed=new["missed"], excess=new["excess"]))
            if report["approved"]:
                data = packet.pack(case.selected, case.project, report)
                require(data == packet.pack(case.selected, case.project, receipt), "changed packet")
                successes.append((case.selected, case.project, data))
    return rows, successes


def measure_all(directory):
    review = Review.load()
    prepared = Prepared.load(review, directory, installation(None, review))
    result = {}
    all_packets = []
    with build(review) as workspace:
        for label, collection in (("board", cases), ("two_exports", split)):
            group = list(collection())
            base = group[0]
            report, _, prior = issue(workspace, Submission(base.selected, base.project))
            require(report["approved"], (label, report.get("first")))
            rows, packets = compare(group, workspace, prior, prepared)
            all_packets.extend(packets)
            result[label] = dict(visits=sum(len(row["status"]) for row in rows),
                                 **{field: sum(len(row[field]) for row in rows)
                                    for field in ("affected", "whole_module", "predicted", "missed", "excess")},
                                 checks_skipped=0, cases=rows)
    audit(all_packets)
    board = result["board"]
    require([board[key] for key in ("visits", "affected", "whole_module", "predicted")] ==
            [124, 53, 55, 53], "board matrix")
    return dict(result, audited=len(all_packets), review=review.identity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = measure_all(args.prepared.resolve())
    publish(HERE / "exports.json", result, args.record)
    print({k: {n: v for n, v in result[k].items() if n != "cases"} for k in ("board", "two_exports")})
