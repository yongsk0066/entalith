"""Compare actual derivations across edits, with and without shared work."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import contextmanager
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import HERE, ROOT, Goal, Project, Selection, canonical, cases, change
sys.path.insert(0, str(ROOT))
from frontend import Analyzer, Prepared
import project_packet as packet
from repair.project import Inputs, compare as measure, forecast
from projects import Submission, run
from replay import Review, ReviewError, Workspace, digest, installation


def require(ok, field):
    if not ok:
        raise AssertionError(field)


@contextmanager
def build(review=None):
    review = review or Review.load()
    with tempfile.TemporaryDirectory() as tmp:
        yield Workspace(review, Path(tmp), installed=installation(None, review))


def issue(ws, item, **options):
    (report, work), = run(ws, [item], **options)
    data = packet.pack(item.selected, item.project, report) if report["approved"] else None
    return report, work, data


def refused(action, reason, *args):
    try:
        action(*args)
    except ReviewError as e:
        require(reason in str(e), str(e))
        return
    raise AssertionError(f"expected refusal containing {reason!r}")


def codes(report):
    return "".join(str(m["report"]["code"]) for m in report["modules"])


def changed(work):
    return "".join(k[0] for k, v in work["changes"].items() if v not in ("same", "source"))


def check(case, report, work):
    require(codes(report) == case.codes, case.label)
    require(changed(work) == case.affected, (case.label, work["changes"]))
    first = next((i for i, c in enumerate(case.codes) if c != "0"), None)
    if first is None:
        require(report["approved"] and report["code"] == 0 and "first" not in report, case.label)
    else:
        require(not report["approved"] and report["code"] == int(case.codes[first]), case.label)
        require(report["first"]["module"] == case.project.order[first]
                and case.reason in report["first"]["reason"], report["first"])
    modules = report["modules"]
    counts = work["kernel"]
    requested = sum(len(m["report"].get("dependencies", [])) for m in modules)
    require(counts["requested"] == requested >= counts["replayed"] >= counts["declarations"], counts)
    if report["approved"]:
        require(counts["replayed"] == counts["declarations"], "committed an extra closure")
    if case.label in {"witness", "row", "chain-break"}:
        require(counts["replayed"] > counts["declarations"], "leaked a failed module's closure")
    if case.label in {"same-answer", "stale"}:
        test = "branch 3, requested 30" if case.label == "same-answer" else "epoch 43, requested 42"
        require(test in report["reason"] and report["first"]["declaration"]["span"]["line"] == 14, test)
    if case.label in {"projection", "witness", "chain-break"}:
        cause = modules[2]["failure"]["cause"]
        if case.label == "chain-break":
            require(cause == modules[1]["failure"], cause)
            cause = cause["cause"]
        require(cause == report["first"], cause)
    if case.label in {"original", "comment", "move", "local-view", "alarm", "advance"}:
        # Both consumers actually refer to the checked export. Only the
        # changed epoch requires a replacement projection calculation.
        expected = ["Pulse.tick"] if case.label == "advance" else ["Board.reading", "Pulse.tick"]
        # After the alarm edit the entire two consumer views coincide.
        references = 4 if case.label == "alarm" else 2
        require(work["recipes"] == expected and work["kernel"]["references"] == references, work)


def recorded(inputs, prediction, report):
    score = measure(inputs, prediction, report)
    require(not score["missed"], score)
    return dict(forecast=digest(canonical(prediction)), predicted=prediction["predicted"],
                unknown=prediction["unknown"], missed=score["missed"], excess=score["excess"],
                changes=score["changes"], failed_roots=score["failed_roots"])


async def predict(edits, review, previous):
    with tempfile.TemporaryDirectory() as temp:
        prepared = Prepared.stage(review, Path(temp), installation(None, review), None)
        analyzer = Analyzer(prepared)
        try:
            result = {}
            for case in edits:
                inputs = Inputs(review, case.selected, case.project, previous)
                # Preserve the original whole-module forecast and its recorded digests.
                prediction = await forecast(inputs, analyzer, project_exports=False)
                print("Before replay", case.label, canonical(prediction).decode(), flush=True)
                result[case.label] = inputs, prediction
            return result
        finally:
            await analyzer.close()


def compare(group, ws, previous, predictions):
    inputs = [Submission(c.selected, c.project) for c in group]
    proposed = [Submission(i.selected, i.project, previous) for i in inputs]
    warm = run(ws, proposed)
    empty = run(ws, inputs)
    inline = run(ws, inputs, share=False)
    base_identity = packet.envelope(previous)["report"]["selection_sha256"]
    for case, (report, work), (ordinary, no_hints), (clean, cold) in zip(
            group, warm, empty, inline, strict=True):
        check(case, report, work)
        require(canonical(clean) == canonical(ordinary) == canonical(report), case.label)
        require(not no_hints["recipes"] and not cold["recipes"] and cold["kernel"] is None, case.label)
        require(no_hints["kernel"] == work["kernel"], case.label)
        selection, project = case.selected, case.project
        if case.label != "original":
            reason = "independent root" if selection.identity != base_identity else "supplied project"
            refused(packet.for_audit, reason, previous, ws.review, selection, project)
        row = dict(edit=case.label, expected=case.affected, observed=changed(work),
                   codes=codes(report), recipes=work["recipes"], kernel=work["kernel"])
        row["impact"] = recorded(*predictions[case.label], clean)
        handoff = None
        if report["approved"]:
            data = packet.pack(selection, project, report)
            require(data == packet.pack(selection, project, clean)
                    == packet.pack(selection, project, ordinary), case.label)
            handoff = (selection, project, data)
            row.update(packet_sha256=digest(data), packet_bytes=len(data),
                       separate_declarations=sum(len(m["report"]["dependencies"]) for m in report["modules"]))
        else:
            row["first"] = report["first"]
            refused(packet.pack, "successful verification", selection, project, report)
        yield row, handoff


def audit(packets):
    # Drop the issuing build. Reconstruct each packet with only the
    # independently acquired roots, then check external sources as well.
    with build() as ws:
        inputs = []
        for selected, source, data in packets:
            recovered = packet.for_audit(data, ws.review, selected, None)
            require(recovered == packet.for_audit(data, ws.review, selected, source) == source, "sources")
            inputs.append(Submission(selected, recovered))
        for item, (_, _, data), (report, work) in zip(
                inputs, packets, run(ws, inputs, share=False), strict=True):
            require(work == dict(kernel=None, recipes=[]), work)
            require(packet.pack(item.selected, item.project, report) == data, "audit mismatch")


def repaired(ws, previous):
    selected = Selection.read(ROOT / "goals/repaired/roots.json")
    project = Project.read(ROOT / "contracts/repaired/project.json", selected)
    report, work, data = issue(ws, Submission(selected, project, previous))
    require(report["approved"] and not work["recipes"] and report["roots"] == ["Service"], "new scope")
    refused(packet.for_audit, "independent root", previous, ws.review, selected, None)
    base = next(cases())
    refused(packet.for_audit, "independent root", data, ws.review, base.selected, None)

    # Extra repair control, outside the prospective matrix. Change the
    # projection at all three sites AND in both independent questions.
    # Only the Service proof can be recovered under those questions.
    alarm, service, pulse = base.selected.roots
    question = alarm.goal.description
    first, = question["branches"]
    updated = dict(question, branches=[dict(first, project=["1110", "0011"])])
    roots = (replace(alarm, goal=Goal(updated)), selected.roots[0], pulse)
    require(service.module == roots[1].module, "different consumer")
    selection = replace(base.selected, roots=roots)
    source = base.project.sources
    modified = tuple(change(text, "project 1111", "project 1110") for text in source[:3]) + source[3:]
    steps = [modified, (*modified[:2], project.sources[0], modified[3])]
    original = packet.envelope(previous)["report"]["modules"]
    history = []
    for texts, want in zip(steps, ["2110", "2100"], strict=True):
        edit = replace(base.project, sources=texts)
        prior = Submission(selection, edit, previous)
        current, info, outgoing = issue(ws, prior)
        cold, _, clean = issue(ws, replace(prior, previous=None), share=False)
        require(canonical(current) == canonical(cold) and clean is outgoing is None, want)
        require(codes(current) == want and info["recipes"] == ["Pulse.tick"], want)
        require(current["modules"][3] == original[3], "unrelated proof changed")
        refused(packet.for_audit, "independent root", previous, ws.review, selection, edit)
        history.append(dict(codes=want, selection=selection.identity, first=current["first"],
                            service=roots[1].goal.identity, packet=outgoing))
    require(current["modules"][2] == report["modules"][0], "repair depends on dropping other roots")
    return (selected, project, data), history


def matrix():
    edits = list(cases())
    rows, packets = [], []
    with build() as ws:
        base = edits[0]
        original = Submission(base.selected, base.project)
        initial, _, previous = issue(ws, original)
        plain, work, plain_data = issue(ws, original, intern=False)
        require(plain_data == previous and plain == initial and work["kernel"]["proofs"] == 0, "no interning")
        predictions = asyncio.run(predict(edits, ws.review, previous))
        for j in range(0, len(edits), 6):
            for row, handoff in compare(edits[j:j+6], ws, previous, predictions):
                rows.append(row)
                if handoff:
                    packets.append(handoff)
                print(row["edit"], row["codes"], row["observed"] or "-", row.get("first", {}).get("reason", ""))
        require(len(rows) == len(edits), "missing comparison")
        handoff, history = repaired(ws, previous)
        packets.append(handoff)
        review = ws.review.identity
    audit(packets)
    # Every module passes through the reader and elaborator. Count even
    # unaffected visits, independent of any savings in proof construction.
    missed = sum(len(set(r["expected"]) - set(r["observed"])) for r in rows)
    excess = sum(len(set(r["observed"]) - set(r["expected"])) for r in rows)
    return dict(review=review, comparisons=len(rows), missed=missed, excess_invalidation=excess,
                module_visits=sum(len(r["codes"]) for r in rows),
                unaffected_visits=sum(len(r["codes"]) - len(r["expected"]) for r in rows),
                impact={key: sum(len(row["impact"][key]) for row in rows)
                        for key in ("predicted", "unknown", "missed", "excess", "failed_roots")},
                prior_refusals=len(rows) - 1, independently_audited=len(packets),
                repaired_sha256=digest(packets[-1][-1]), recovery=history, edits=rows)


def publish(file, values, record):
    data = json.dumps(values, indent=2, sort_keys=True) + "\n"
    if record:
        file.write_text(data)
    else:
        require(file.read_text() == data, f"reproduction differs from {file.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = matrix()
    publish(HERE / "changes.json", result, args.record)
    print({k: v for k, v in result.items() if k != "edits"})
