"""Check event explanations and independently reproduce every complete report."""
from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "editor")]
from fixtures import CASES, CONTRACTS, GOALS, image, source
from client import Editor
from reference import cli
from run import Study, canonical, require


def bad_keep():
    return source("early").replace("keep 2;", "keep 2 3;")


def reference(output):
    reports = {}
    with tempfile.TemporaryDirectory(prefix="sampling-") as tmp:
        artifact = Path(tmp) / "pair.wasm"
        artifact.write_bytes(image())
        packet = Path(tmp) / "early.vproof"
        for name, key, status, prefix in CASES:
            report = cli("verify", CONTRACTS / f"{name}.ent", GOALS / f"{key}.json",
                         artifact=artifact, bundle=packet if name == "early" else None)
            require(report["status"] == status and len(report["checked"]) == prefix, name)
            reports[name] = report
            print("CLI", name, status, prefix, flush=True)
        broken = Path(tmp) / "keep.ent"
        broken.write_text(bad_keep())
        for name, status in (("before-edit", "REJECTED"), ("after-edit", "ACCEPTED")):
            report = cli("verify", broken, GOALS / "reader.json", artifact=artifact)
            require(report["status"] == status, name)
            reports[name] = report
            broken.write_text(source("early"))
        artifact.write_bytes(image()[:-1])
        denied = cli("verify", CONTRACTS / "early.ent", GOALS / "reader.json", artifact=artifact)
        require(denied["status"] == "REJECTED" and "goal SHA-256" in denied["reason"], "digest")
        reports["digest"] = denied
        artifact.write_bytes(image())
        for method, compared in [("embedded", None), ("supplied", artifact)]:
            r = cli("audit", CONTRACTS / "early.ent", GOALS / "reader.json",
                    bundle=packet, artifact=compared)
            require(r["status"] == "AUDITED" and r.get("artifact_origin", "supplied") == method, method)
            reports[method] = r
    with output.open("x") as f:
        json.dump(reports, f)


def navigate(study):
    q = study.q
    lines = source("early").splitlines()
    for line, word, declaration in [(10, "frame", 4), (23, "frame", 4), (24, "jobs", 10),
                                     (25, "path", 24), (26, "bounds", 25)]:
        col = lines[line].index(word) + 1
        actual = q("definition", line=line, col=col)
        require(actual == [declaration], (line, word, actual))
        options = q("completion", line=line, col=col)
        require(word in options, (word, options))
    for line, word in [(1, "sampling"), (23, "calibrate"), (24, "dispatch"), (25, "cover")]:
        options = q("completion", line=line, col=lines[line].index(word) + 1)
        require(word in options, (word, options))
    for line, terms in [(7, ["Calibration", "ideal 96", "may exclude"]),
                        (16, ["Event 6", "dispatch", "Before", "outstanding ticket 3",
                              "After", "3 credits left"]),
                        (20, ["Before", "pending [2, 3]", "After", "pending [2]", "unique 00"])]:
        text = study.hover(line, 3)
        require(all(x in text for x in terms), text)


def visit(s, program, packet):
    e, q = s.e, s.q
    for name, _, _, _ in CASES:
        (e.cases / f"sample-{name}.ent").write_text(source(name))
    tokens = dict(q("syntax", name="sample-early"))
    require(tokens["take"] == tokens["narrow"] and tokens["take"].endswith(
        ("entKeyword", "keyword.control.entalith")), tokens)
    require(tokens["symmetric"].endswith(("entScreen", "storage.modifier.entalith")), tokens)
    require(not (e.home/"launched").exists(), "syntax started the server")
    program.write_bytes(image())
    for name, key, status, depth in CASES:
        goal = e.cases / f"sample-{key}.json"
        goal.write_bytes((GOALS / f"{key}.json").read_bytes())
        q("open", name="sample-" + name)
        s.unapproved(2, 2)
        if name == "early":
            navigate(s)
        if name == "stale":
            text = s.hover(24, 4)
            require("Refused" in text and "expected 18, received 17" in text, text)
        if name in ("directed", "loose"):
            text = s.hover(7, 4)
            require(("may exclude" if name == "directed" else "retain") in text, text)
        inputs = {"expect": str(goal), "artifact": str(program)}
        extra = {"bundle": str(packet)} if name == "early" else {}
        r = s.review("sample-" + name, status, **inputs, **extra)
        require(len(r["checked"]) == depth, name)
        summary = s.hover(2, 2)
        study = r["sampling"]
        require(study["summary"] in summary, (name, summary))
        costs = ("direct exclusion" if study["route"] == "direct" else
                 f"reservations {study['charges']}/{study['budget']}")
        require(costs in summary, (name, summary))
        if name == "refuted":
            require("bounds rule out inconsistent" in summary and "seen [1=00]" in summary, summary)
        if status == "ACCEPTED":
            require("ACCEPTED" in summary, summary)
        else:
            span = r["span"]
            s.diagnostic(name, r["reason"], "verify", span["line"], span["column"], span["end_column"])
            text = s.hover(span["line"]-1, span["column"]-1)
            require(f"{depth} kernel checked" in text, text)
        if name == "early":
            program.write_bytes(image()[:-1])
            s.unapproved(20, 3)
            s.review("digest", "REJECTED", **inputs)
            program.write_bytes(image())
        q("close")


def repair(s, program):
    e, q = s.e, s.q
    path = e.cases / "sample-keep.ent"
    path.write_text(bad_keep())
    q("open", name="sample-keep")
    inputs = {"expect": str(e.cases / "sample-reader.json"), "artifact": str(program)}
    before = s.review("before-edit", "REJECTED", **inputs)
    require("keep exactly" in before["reason"], before["reason"])
    preview = e.result(e.request_edit("preview", selection=dict(inputs, generate=False)))["result"]
    report = preview["report"]
    option, = report["proposals"]
    require(report["approved"] is False and option["route"] == "Repair the keep list",
            "unexpected schedule proposal")
    require(q("text") == bad_keep(), "preview applied a change")
    result = e.result(e.request_edit("apply", offer=preview["offer"], proposal=option["id"]))
    require(result.get("result") == option["proposed_sha256"], result)
    s.unapproved(20, 3)
    require(q("text") == source("early") and path.read_text() == bad_keep(), "edit scope")
    require(q("save") and path.read_text() == source("early"), "save repair")
    after = s.review("after-edit", "ACCEPTED", **inputs)
    require(before["goal_sha256"] == report["goal_sha256"] == after["goal_sha256"], "new question")
    require(before["artifact_sha256"] == after["artifact_sha256"], "new image")
    require(q("close"), "close repair")


def client(args):
    full = json.loads(args.reference.read_bytes())
    e = Editor(args.mode, args.output.resolve(), args.prepared.resolve())
    s = Study(e)
    program, packet = e.cases / "sample.wasm", e.home / "early.vproof"
    try:
        visit(s, program, packet)
        repair(s, program)
    finally:
        e.stop()
    require((e.home / "stopped").exists(), "server did not stop before audit")
    for method, compared in [("embedded", None), ("supplied", program)]:
        r = cli("audit", e.cases/"sample-early.ent", e.cases/"sample-reader.json",
                artifact=compared, bundle=packet)
        require(r["status"] == "AUDITED", method)
        s.records[method] = r
        s.measure["outcomes"][method] = r["status"]
    records = {k.removeprefix("sample-"): v for k, v in s.records.items()}
    require(records.keys() == full.keys(), "incomplete CLI comparison")
    for key, actual in records.items():
        expected = full[key]
        if canonical(actual) != canonical(expected):
            raise AssertionError((key, sorted(k for k in actual.keys() | expected.keys()
                if k not in actual or k not in expected or canonical(actual[k]) != canonical(expected[k]))))
    results = {k: s.measure[k] for k in ("editor", "version", "locations", "outcomes", "durations_ms")}
    results.update(identical_reports=len(full), review=records["early"]["review_sha256"],
                   bundle=sha256(packet.read_bytes()).hexdigest())
    (e.home / "results.json").write_text(json.dumps(results, indent=2)+"\n")
    print(e.kind, "identical CLI reports", len(full), flush=True)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["reference", "neovim", "vscode"])
    p.add_argument("output", type=Path, help="new reference file or new editor workspace")
    p.add_argument("--prepared", type=Path)
    p.add_argument("--reference", type=Path)
    args = p.parse_args()
    if args.mode != "reference" and not (args.prepared and args.reference):
        p.error("client run requires --prepared and --reference")
    return args


if __name__ == "__main__":
    opts = arguments()
    if opts.mode == "reference":
        reference(opts.output)
    else:
        client(opts)
