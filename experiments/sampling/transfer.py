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

    def draft(name, *args, expect=goal, refusal=None):
        output = work / (name + ".ent")
        cmd = [sys.executable, "-ISB", ROOT/"bin/entalith-search", "--expect", expect, "--artifact", image,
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
    draft("stale-pause", "--resume", stale, refusal="invalid saved schedule")
    # Keep the saved source fixed and independently change only the reviewer input.
    spec = json.loads(goal.read_bytes())
    for name, update, reason in [
        ("another-budget", {"credits": spec["credits"] + 1}, "credit limit differs"),
        ("another-order", {"worlds": spec["worlds"][::-1]}, "candidate ID differs"),
        ("another-epoch", {"epoch": spec["epoch"] + 1}, "expected exposure"),
    ]:
        changed = work / (name + ".json")
        changed.write_text(json.dumps(spec | update), encoding="ascii")
        draft(name, "--resume", stop, expect=changed, refusal=reason)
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
    # An empty lower bound is no reason to split a group whose head
    # cannot survive. Both goals used to exhaust the budget and stay open.
    worlds = spec["worlds"]
    for name, update, expected, charges in [
        ("void", dict(observed=[0, 1], decision="inconsistent", credits=4), [], 1),
        ("head", dict(worlds=[worlds[i] for i in (3, 0, 1)], credits=3), [[43, 202]], 3),
    ]:
        target = work / (name + ".json")
        target.write_text(json.dumps(spec | update), encoding="ascii")
        planned = draft(name, expect=target)
        result = measure(name, lambda: cli("verify", planned, target, artifact=image))
        require(result["status"] == "ACCEPTED" and result["approved"]
                and result["goal_sha256"] == issued[name]["goal_sha256"]
                and result["sampling"]["charges"] == charges
                and result["sampling"]["records"][1]["operation"] == "narrow"
                and issued[name]["calls"] == expected and not issued[name]["paused"], name)
        rows[name] = result
        print(name, "ACCEPTED reservations", charges, flush=True)

    # A full 16-candidate search needs 31 reservations. Two interruptions
    # bring the history to 66 events, beyond a fixed cap of 64.
    many = work / "sixteen.json"
    population = [dict(spec["worlds"][0], id=i) for i in range(11, 25)] + spec["worlds"][2:]
    many.write_text(json.dumps(spec | {"worlds": population, "credits": 31}), encoding="ascii")
    last = None
    calls = []
    for n, limit in enumerate([3, 3, 25]):
        name = f"batch-{n}"
        prior = ["--resume", last] if last else []
        last = draft(name, "--strategy", "complete", "--limit", str(limit), *prior, expect=many)
        calls.extend(issued[name]["calls"])
        require(issued[name]["paused"] is (n < 2), "unexpected pause")
    require(calls == [[i, 202] for i in range(11, 25)] + [[62, 204], [5, 186]], "missed or repeated call")
    large = measure("two-resumes", lambda: cli("verify", last, many, artifact=image))
    require(large["approved"] and large["status"] == "ACCEPTED"
            and all(large["goal_sha256"] == issued[f"batch-{i}"]["goal_sha256"] for i in range(3))
            and large["sampling"]["charges"] == 31 and len(large["sampling"]["records"]) == 66
            and large["sampling"]["final"]["pending"] == [], "incomplete resumed search")
    rows["two-resumes"] = large
    print("two-resumes ACCEPTED 16 candidates, 31 charges, 66 events", flush=True)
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
