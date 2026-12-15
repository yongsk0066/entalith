"""Replay the cut laws and changed histories. Optionally measure the two proof terms."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import platform
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import HERE, ROOT, Review, canonical, digest, require
from observe import check_service
from evidence import Packet, Submission, pack, run
from fixtures import GOALS, image, source
from goals import Goal
from replay import ReviewError, Workspace, call, installation


def changes():
    program = image()
    text = source("early")
    goal = Goal.from_file((GOALS / "reader.json").read_bytes())
    obj = goal.description

    def case(name, body, updates=None, verdict="ACCEPTED", why="", wasm=program):
        return name, Submission(Goal({**obj, **(updates or {})}), body, wasm), verdict, why

    yield case("original", text)
    header, jobs = text.split("schedule jobs")
    yield case("epoch", header.replace("at 17", "at 18") + "schedule jobs" + jobs,
               dict(epoch=18), "REJECTED", "stale epoch")
    lines = text.splitlines(keepends=True)
    i = next(i for i, line in enumerate(lines) if "world 1 at" in line)
    lines[i], lines[i+1] = lines[i+1], lines[i]
    a, b, c = obj["worlds"]
    yield case("order", "".join(lines), dict(worlds=[b, a, c]), "REJECTED", "wrong region")
    yield case("low", text.replace("credits 6", "credits 3"), dict(credits=3), "REJECTED", "credits spent")
    yield case("high", text.replace("credits 6", "credits 7"), dict(credits=7))
    yield case("screen", text.replace("using symmetric", "using directed"))
    for name, lo, hi in (("band", 19, 21), ("unused", 20, 22)):
        yield case(name, text.replace("band 20 20", f"band {lo} {hi}"), dict(observed=[lo, hi]))
    yield case("rival", text.replace("band 20 20", "band 20 24"), dict(observed=[20, 24]),
               "REJECTED", "keep exactly [2, 3]")
    yield case("conflict", source("conflict").replace("at 18", "at 17"),
               dict(observed=[20, 24], decision="conflict"))
    damaged = bytes([program[0] ^ 1]) + program[1:]
    yield case("image", text, dict(image_sha256=digest(damaged)), "REJECTED", wasm=damaged)
    yield case("event", text.replace("pause at 17", "pause at 18"), {}, "REJECTED", "stale epoch")
    resume = "  resume at 17;\n"
    yield case("twice", text.replace(resume, 2 * resume), {}, "REJECTED", "already running")


@contextmanager
def build():
    review = Review.load()
    with tempfile.TemporaryDirectory() as tmp:
        ws = Workspace(review, Path(tmp), installed=installation(None, review))
        ws.stage("language.Main", main=True)
        for file in ("experiments/sampling/Reference", "experiments/sampling/Continuation",
                     "experiments/session/Cuts", "experiments/session/Fair"):
            compile_file(ws, file, (ROOT / f"{file}.lean").read_text())
        yield ws


def compile_file(ws, name, body):
    path = ws.work / f"{name}.lean"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "-o",
          path.with_suffix(".olean"), path.relative_to(ws.work)], ws.work, ws.env)


def study(ws, name, *args):
    script = ws.work / f"{name}.lean"
    script.write_bytes((HERE / script.name).read_bytes())
    return call([ws.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run", script.name,
                 *args], ws.work, ws.env, timeout=420)


def matrix(ws):
    rows = list(changes())
    reports = run(ws, [item for _, item, _, _ in rows])
    previous = pack(rows[0][1], reports[0])
    claims = {}
    for (label, item, status, reason), report in zip(rows, reports, strict=True):
        require(report["status"] == status and reason in report.get("reason", ""),
                (label, report["status"], report.get("reason")))
        require(report["approved"] is (status == "ACCEPTED"), label)
        if label != "original":
            try:
                Packet.read(ws.review, item.goal, previous, source=item.source, artifact=item.artifact)
            except ReviewError:
                pass
            else:
                raise ValueError(f"stale packet accepted for {label}")
        progress = report.get("sampling", {})
        claims[label] = dict(status=status, checked=len(report["checked"]),
                             events=len(progress.get("records", [])), inputs=report["inputs_sha256"],
                             charges=progress.get("charges"), report=digest(canonical(report)))
    require(len({c["inputs"] for c in claims.values()}) == len(rows), "duplicate submission identity")
    require(claims["twice"]["events"] == 9, "wrong first refusal")
    return claims


def proof(ws):
    name = "independent.json"
    _, first, _, _ = next(changes())
    (ws.work / name).write_bytes(canonical(first.request(ws.review)))
    result = json.loads(study(ws, "Replay", name))
    require(result["theorems"] == 11 and result["different"] == 9 and
            set(result["axioms"]) == {"propext", "Quot.sound"}, result)
    queue = result["service"]
    require(queue["theorems"] == 4 and set(queue["axioms"]) == {"propext", "Quot.sound"}, queue)
    return result


def suffixes():
    yield """import experiments.session.Cuts
open Entalith.Search Entalith.Sampling ContinuationStudy PairReference CutStudy
set_option maxRecDepth 8192
set_option maxHeartbeats 1000000"""
    for n in (10, 64, 124):
        pad = ", ".join([".pause 17, .resume 17"] * ((n-10)//2))
        yield f"""def pre{n} : Schedule := ⟨6, .symmetric, [{pad}] ++ paused⟩
theorem save{n} : Prefix image scene pre{n} atPause := ⟨ready, rfl⟩"""
        for j in range(5):
            owner = 9+j
            yield f"""def rest{n}_{j} : List Event :=
  [.resume 17, .take ⟨17,4,{owner},2⟩, .submit ⟨17,4,{owner},2⟩ (.narrow [2])]
def all{n}_{j} : Schedule := {{pre{n} with events := pre{n}.events ++ rest{n}_{j}}}
theorem full{n}_{j} : Contract image scene (.unique 0) :=
  resolve _ _ _ _ (cover _ _ _ ready (dispatch scene all{n}_{j} rfl)) rfl
theorem part{n}_{j} : Contract image scene (.unique 0) :=
  finish (rest := rest{n}_{j}) (last := atAnswer) save{n} rfl rfl rfl"""


def cost(ws, path):
    compile_file(ws, "Suffixes", "\n\n".join(suffixes()) + "\n")
    rows = [json.loads(line) for line in study(ws, "Cost").splitlines()]
    require(len(rows) == 45, "incomplete trials")
    with path.open("x") as out:
        print(json.dumps(dict(review=ws.review.identity, os=platform.system(), arch=platform.machine(),
                              format="entalith.continuation-study/1")), file=out)
        for row in rows:
            print(json.dumps(row), file=out)


def main(args):
    with build() as ws:
        check_service(ws, study)
        record = dict(review=ws.review.identity, kernel=proof(ws), changes=matrix(ws))
        print(record["kernel"])
        for label, row in record["changes"].items():
            print(label, row["status"], row["checked"], row["events"], row["charges"])
        if args.record:
            with args.record.open("x") as out:
                print(json.dumps(record, indent=2), file=out)
        else:
            reference = json.loads((HERE / "changes.json").read_bytes())
            require(canonical(reference) == canonical(record), "changed replay results")
        if args.cost:
            cost(ws, args.cost)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    p.add_argument("--cost", type=Path)
    main(p.parse_args())
