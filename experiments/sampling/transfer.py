"""Draft, interrupt, resume and independently audit an unregistered sensor goal."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "editor"))
from reference import cli


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def exercise(engine, work):
    work.mkdir()
    goal, image = work / "sensor.json", work / "sensor.wasm"
    goal.write_bytes((HERE / "sensor.json").read_bytes())
    image.write_bytes((engine / "sensor.wasm").read_bytes())
    digest = sha256(image.read_bytes()).hexdigest()
    rows = {}
    issued = {}
    costs = {}

    def measure(name, fn):
        start = time.perf_counter()
        value = fn()
        costs[name] = round(time.perf_counter()-start, 3)
        return value

    def draft(name, *args, refusal=None):
        output = work / (name + ".ent")
        cmd = [sys.executable, "-ISB", ROOT/"bin/entalith-search", "--expect", goal, "--artifact", image,
               "--json", "--output", output, *args]
        result = measure("draft-" + name, lambda: subprocess.run(
            cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, timeout=360))
        if refusal:
            require(result.returncode == 3 and refusal in result.stderr.decode()
                    and not output.exists(), (name, result.stderr[-500:]))
            print(name, "refused", refusal, flush=True)
            return
        require(result.returncode == 0, result.stderr[-500:])
        data = json.loads(result.stdout)
        require(data["approved"] is False and data["source"].encode("ascii") == output.read_bytes(), name)
        issued[name] = data
        print(name, "new calls", data["calls"], flush=True)
        return output

    def check(name, src, status, bundle=None, mode="verify", supplied=True):
        report = measure(name, lambda: cli(mode, src, goal, artifact=image if supplied else None,
                                           bundle=bundle))
        require(report["status"] == status, (name, report["status"], report.get("reason")))
        require(report["approved"] is (status in ("ACCEPTED", "AUDITED")), name)
        require(report["artifact_sha256"] == digest, name)
        require(report["goal_sha256"] == issued["stop"]["goal_sha256"], name)
        rows[name] = report
        print(name, status, report.get("reason", report.get("goal")), flush=True)
        return report

    stop = draft("stop", "--owner", "21", "--limit", "2")
    require(issued["stop"]["paused"] and issued["stop"]["remaining"] == 5
            and issued["stop"]["calls"] == [[43, 202]], "wrong partial search")
    partial = check("stop", stop, "OPEN")
    require(partial["sampling"]["final"]["pending"] == [[8, 62, 5]], "lost pending work")
    resume = draft("resume", "--resume", stop, "--owner", "17")
    require(not issued["resume"]["paused"] and issued["resume"]["remaining"] == 4
            and issued["resume"]["calls"] == [], "unexpected reread")
    packet = work / "early.vproof"
    success = check("resume", resume, "ACCEPTED", packet)
    require(success["sampling"]["final"]["pending"] == [[8]], "no pending twin")
    require("narrow 3 at 91 owner 17 head 8 keep 8;" in resume.read_text(), "resume identity")

    stale = work / "stale.ent"
    stale.write_text(stop.read_text().replace("pause at 91", "pause at 90"))
    draft("stale-return", "--resume", stale, refusal="invalid saved schedule")
    draft("switched", "--resume", stop, "--screen", "symmetric", refusal="screening rule differs")
    draft("not-paused", "--resume", resume, refusal="not paused")
    bad = work / "wrong.ent"
    bad.write_text(resume.read_text().replace("returned 202", "returned 200"))
    refused = check("wrong", bad, "REJECTED")
    require(refused["checked"] == success["checked"][:1]
            and "sampler returns 202" in refused["reason"], "missing execution premise")

    for strategy in ("complete", "direct"):
        file = draft(strategy, "--strategy", strategy)
        verified = check(strategy, file, "ACCEPTED")
        require(verified["statement"] == success["statement"], "goal changed")
    require(issued["complete"]["calls"] == [[43, 202], [8, 202], [62, 204], [5, 186]]
            and issued["complete"]["remaining"] == 0
            and rows["complete"]["sampling"]["final"]["pending"] == [], "incomplete search")
    require(issued["direct"]["calls"] == [] and not rows["direct"]["sampling"]["records"],
            "direct route scheduled work")

    # A third party needs only the independent goal and packet. Also compare
    # against the supplied files in a separate invocation.
    embedded = check("embedded", None, "AUDITED", packet, "audit", False)
    require(embedded["artifact_origin"] == "embedded", "missing provenance")
    audit = check("supplied", resume, "AUDITED", packet, "audit")
    require(audit.get("artifact_origin", "supplied") == "supplied", "file not compared")
    require(audit["bundle_sha256"] == success["bundle_sha256"] == embedded["bundle_sha256"], "packet")
    summary = dict(review=success["review_sha256"], goal=success["goal_sha256"],
                   bundle=success["bundle_sha256"], bytes=packet.stat().st_size, seconds=costs,
                   reports={k: v["status"] for k, v in rows.items()},
                   calls={k: v["calls"] for k, v in issued.items()})
    (work / "results.json").write_text(json.dumps(summary, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    exercise(args.engine.resolve(), args.work.resolve())
