"""Apply ordinary binary proofs and counterexamples to numeric records in a fresh kernel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(HERE), str(HERE.parent / "callers")]
from goals import Goal, decode
from records import records
from pair import compare
from replay import PLAN_LIMIT, Review, Workspace, bounded_read, call, installation, module_file


def prepare(ws, domain):
    names = ["callers.Audit", "application.Reading", "application.Translation", "application.Planes",
             "application.Storage", "application.Measured"]
    if domain == "join":
        names += ["callers.Words", "callers.Chart", "callers.ChartInput",
                  "application.Connection", "application.ConnectMain"]
    else:
        names += ["application.Consumer", "application.RegistryMain"]
    sources = ws.sources_for("language.Change")
    if domain == "registry":
        sources.update(ws.sources_for("library.wasm.Contract"))
    for name in names:
        module = "experiments." + name
        sources[module] = (ROOT / module_file(module)).read_bytes()
    driver = "experiments." + names[-1]
    ws.compile(sources, main=driver)
    return driver


def questions(domain, hits=None):
    def goal(task):
        return Goal.from_file((HERE / domain / task / "goal.json").read_bytes())

    submissions = HERE / "submissions"
    readings = [dict(raw=goal(task).raw.decode("ascii"),
                     plan=(submissions / f"{domain}-ent-{task}" / "proof.ent").read_text("ascii"))
                for task in ("base", "one")]
    target = goal("two")
    disputes = []
    for route in ("ent", "lean"):
        data = decode((submissions / f"{domain}-{route}-two" / "pair.json").read_bytes())
        compare(target, data)
        values = {k: int(v["bits"][::-1], 2) for k, v in data.items()}
        disputes.append(dict(raw=target.raw.decode("ascii"), **values))
    study = dict(tables=list(records(domain)), readings=readings, disputes=disputes, transfer=None)
    if domain == "registry":
        return study
    for name, hit in zip(("captured", "negative"), hits, strict=True):
        handout = decode((HERE / "join" / f"{name}.json").read_bytes())
        if (handout["revision"] != bytes(hit[0]).hex()
                or handout["chart"]["codewords"] != bytes(hit[22]).hex()
                or handout["chart"]["payload"] != bytes(hit[23]).hex()):
            raise ValueError("handout and chart have different revision, data bytes or payload")
    return dict(study=study, hits=hits)


def execute(ws, domain, data):
    driver = prepare(ws, domain)
    path = ws.work / "connection.json"
    path.write_text(json.dumps(data))
    cmd = [ws.lean, "-DwarningAsError=true", "-DautoImplicit=false", "--run", module_file(driver), path]
    return json.loads(call(cmd, ws.work, ws.env, timeout=420))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--registry", action="store_true", help="use the literal records")
    choice.add_argument("--replay", type=Path, help="caller capture directory for the join")
    parser.add_argument("--expect", help="independent SHA-256 of manifest.json for the join")
    parser.add_argument("--transport", type=Path, help="also bind the transferred proof to the new table")
    args = parser.parse_args()
    if (args.replay is None) != (args.expect is None):
        parser.error("--replay and --expect are required together")
    review = Review.load()
    domain = "registry" if args.registry else "join"
    hits = None
    if domain == "join":
        import receipt
        _, joins = receipt.read(args.replay, review, args.expect)
        hits = joins[:2]
    data = questions(domain, hits)
    if args.transport:
        study = data["study"] if domain == "join" else data
        prior, now = (Goal.from_file(row["raw"].encode("ascii")) for row in study["readings"])
        evidence = bounded_read(args.transport, "transport", PLAN_LIMIT).decode("ascii")
        now.assess("preserve", prior).request(review, evidence, None, check=False)
        study["transfer"] = evidence
    with tempfile.TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        result = execute(ws, domain, data)
    if args.registry and result.get("components") != 2:
        raise ValueError("missing downstream component proofs")
    if args.transport and result.get("transferred") != 1:
        raise ValueError("missing transported proof")
    if (result["tables"], result["recovered"], result["refuted"]) != (3, 2, 2):
        raise ValueError("incomplete study replay")
    print(json.dumps(dict(result, domain=domain, manifest=args.expect, review=review.identity), sort_keys=True))


if __name__ == "__main__":
    main()
