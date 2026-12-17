"""Time the four public edits in new processes. Only run reviewed study code."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import (APP, PILOT, ROOT, Goal, check_capture, controls, decode, diagnose,
                      digest, require, solution)
from goals import canonical
from replay import POLICY, Review

CASES = ("one", "two")
DOMAINS = ("join", "registry")
ARMS = ("lean", "ent")
REFERENCE = "19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07"


def expected(domain, case, arm):
    """The historical control specifies the exact failure, including its stage."""
    key = [domain, "repair" if case == "one" else "loss", arm]
    rows = (json.loads(s) for s in (PILOT / "feedback.jsonl").read_text().splitlines()[1:])
    reason, = {r["stale"] for r in rows if r["task"][1:] == key}
    if arm == "lean":
        return "kernel.type", reason
    return ("contract.epoch" if domain == "join" else
            "contract.equation" if case == "one" else "contract.row-count"), reason


def validate_attempt(domain, case, arm, source, goal, review, code, raw, *, stale=False, audit=False):
    result = decode(raw)
    binding = dict(source_sha256=digest(source), goal_sha256=goal.identity,
                   review_sha256=review.identity, policy=POLICY, lean=review.lock["lean_commit"])
    require(all(result.get(k) == v for k, v in binding.items()), "attempt binding")
    require(type(code) is int and type(result["code"]) is int and code == result["code"], "exit status")
    event = dict(**binding, raw_goal_sha256=digest(goal.raw), stdout=digest(raw), code=code)
    if stale:
        stage, reason = expected(domain, case, arm)
        require(code == 1 and result.get("reason") == reason and not result.get("checked")
                and not result.get("approved") and (arm == "lean" or result["status"] == "REJECTED"),
                "wrong stale refusal")
        return dict(event, stage=stage, reason=reason)
    require(code == 0 and result["checked"] and set(result["axioms"]) <= {"propext", "Quot.sound"},
            "missing checked proof")
    if arm == "ent":
        require(result["approved"] is True and (not audit or result["status"] == "AUDITED"),
                "not approved")
    return dict(event, stage="audit" if audit else "issue", statement=digest(canonical(result["statement"])),
                axioms=result["axioms"], declarations=len(result["dependencies"]))


def compile_table(folder, domain, case):
    code = APP / domain
    work = folder / "capture"
    work.mkdir()
    if domain == "join":
        for source in (code / "probe.rs", code / case / "store.rs"):
            shutil.copyfile(source, work / source.name)
        subprocess.run(["rustc", "+1.100.0", "--edition=2021", "-Dwarnings", "probe.rs"],
                       cwd=work, check=True, timeout=120)
        chart = decode((code / "captured.json").read_bytes())["chart"]
        sample = bytes.fromhex(chart["codewords"])
        data = subprocess.check_output([work / "probe"], input=sample, cwd=work, timeout=30)
        index = sum((sample[i] >> 4) << (4*j) for j, i in enumerate((16, 13, 14)))
        require(data[:2] == data[2+index*2:4+index*2], "missing captured input")
        return data[2:]
    for file in ("Cargo.toml", "Cargo.lock", "lib.rs", "probe.rs"):
        shutil.copyfile(code / file, work / file)
    shutil.copyfile(code / case / "emit.rs", work / "emit.rs")
    return subprocess.check_output(["cargo", "+1.100.0", "run", "--quiet", "--release",
                                    "--offline", "--locked", "--bin", "probe"], timeout=300, cwd=work,
                                   env=dict(os.environ, CARGO_TARGET_DIR=str(work / "target")))


def proof(folder, domain, case, arm, src, question, review, phase):
    goal = Goal.from_file(question.read_bytes())
    source = src.read_bytes()
    packet = folder / "evidence.vproof"
    audit = phase == "receive"
    if arm == "lean":
        args = [PILOT / "direct.py", src]
    elif audit:
        args = [ROOT / "bin/entalith", "audit", packet, "--source", src]
    else:
        args = [ROOT / "bin/entalith", "verify", src]
        if phase == "issue":
            args += ["--bundle", packet]
    run = subprocess.run([sys.executable, "-ISB", *args, "--expect", question, "--json"],
                         cwd=folder, capture_output=True, timeout=300)
    require(src.read_bytes() == source and question.read_bytes() == goal.raw, "input changed")
    event = validate_attempt(domain, case, arm, source, goal, review, run.returncode, run.stdout,
                             stale=phase == "stale", audit=audit)
    return dict(event, stderr=digest(run.stderr))


def check_pair(folder, src, question):
    goal = Goal.from_file(question.read_bytes())
    raw = src.read_bytes()
    result = subprocess.check_output([sys.executable, "-ISB", APP / "pair.py", src, "--expect", question],
                                     cwd=folder, timeout=60)
    parts = result.decode().split()
    require(len(parts) == 6 and parts[::2] == ["CONFLICT", "and", "at"] and parts[5] == goal.identity
            and parts[1] != parts[3] and src.read_bytes() == raw and goal.raw == question.read_bytes(),
            "unconfirmed pair")
    return dict(source_sha256=digest(raw), goal_sha256=goal.identity, stdout=digest(result),
                readings=[parts[1], parts[3]])


class Clock:
    def __init__(self, task, log):
        self.task = task
        self.start = monotonic_ns()
        self.log = log

    def mark(self, role, operation, fn):
        start = monotonic_ns() - self.start
        try:
            info = fn()
        except Exception as err:
            self.record(role, operation, start, {"failed": type(err).__name__})
            raise
        self.record(role, operation, start, info)
        return info

    def record(self, role, operation, start, info):
        event = dict(task=self.task, role=role, operation=operation, start=start,
                     end=monotonic_ns() - self.start, details=info)
        event["id"] = digest(canonical(event))
        self.log.write(json.dumps(event, sort_keys=True) + "\n")
        self.log.flush()


def trial(temp, domain, arm, case, review, log, *, check_proof=proof):
    """Each side chooses its question before the source transfer."""
    author, reader = temp / "author", temp / "reader"
    author.mkdir()
    reader.mkdir()
    clock = Clock([domain, arm, case], log)
    reference = APP / domain / case / "goal.json"
    now = Goal.from_file(reference.read_bytes())
    old = Goal.from_file((APP / domain / "base/goal.json").read_bytes())
    previous = solution(domain, arm, "base")
    base = previous.read_bytes()
    prior = author / "previous"
    prior.write_bytes(base)
    for path in (author, reader):
        (path / "goal.json").write_bytes(reference.read_bytes())
    sent = author / "answer"
    incoming = reader / "answer"

    def capture(path):
        return check_capture(domain, case, compile_table(path, domain, case), now)

    def materialize():
        raw = solution(domain, arm, case).read_bytes()
        sent.write_bytes(raw)
        return dict(source=digest(raw), size=len(raw))

    def inspect(path):
        data = (path / "answer").read_bytes()
        return diagnose(old, now, base, arm, decode(data) if case == "two" else None)

    def check(path, phase):
        if case == "two":
            return check_pair(path, path / "answer", path / "goal.json")
        return check_proof(path, domain, case, arm, path / "answer", path / "goal.json", review, phase)

    def deliver():
        shutil.copyfile(sent, incoming)
        contents = {"answer": digest(incoming.read_bytes())}
        if (author / "evidence.vproof").exists():
            packet = reader / "evidence.vproof"
            shutil.copyfile(author / packet.name, packet)
            contents["packet"] = digest(packet.read_bytes())
        return contents

    first = clock.mark("author", "capture", lambda: capture(author))
    if case != "base":
        clock.mark("author", "stale", lambda: check_proof(author, domain, case, arm, prior,
                                                            author / "goal.json", review, "stale"))
    clock.mark("author", "materialize", materialize)
    explanation = clock.mark("author", "inspect", lambda: inspect(author))
    issue = clock.mark("author", "issue", lambda: check(author, "issue"))
    clock.mark("transfer", "deliver", deliver)
    require(first == clock.mark("reader", "capture", lambda: capture(reader)), "observation changed")
    accepted = clock.mark("reader", "receive", lambda: check(reader, "receive"))
    require(all(accepted[k] == v for k, v in issue.items() if k not in ("stage", "stdout", "stderr")),
            "recipient result changed")
    require(explanation == clock.mark("reader", "explain", lambda: inspect(reader)), "wrong diagnosis")


def order():
    for case in ("base", *CASES):
        for i, domain in enumerate(DOMAINS):
            for arm in (ARMS if (i + int(case == "two")) % 2 == 0 else ARMS[::-1]):
                yield domain, arm, case


def run(output):
    review = Review.load()
    require(review.identity == REFERENCE, "reference requires the 0.9 review")
    with output.open("x") as log:
        log.write(json.dumps(dict(format="entalith.handoff/1", review=review.identity,
                                  os=platform.system(), arch=platform.machine(),
                                  python=platform.python_version(), clock="monotonic_ns")) + "\n")
        for key in order():
            print(*key, flush=True)
            with TemporaryDirectory() as temp:
                trial(Path(temp), *key, review, log)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    controls()
    run(args.output)
