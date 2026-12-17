"""Pay for independent installations and inline receipt on the existing board workload."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY.parent / "projects"))
from measure import CLI, HERE, ORDER, ROOT, Review, baseline, canonical, digest, materialize, require
from report import decode, expectations, read as project_record

PREPARED = ROOT / "bin/entalith-prepared"
PRIOR = HERE / "performance.jsonl"
ORDERS = ("ABC", "BCA", "CAB", "CBA", "ACB", "BAC")
ROLES = ("author", "reader")
FORMAT = "entalith.project-handoff/1"


def reference():
    meta, _ = project_record(PRIOR)
    return meta["cases"], expectations(meta, Review.load())


def study():
    return dict(format=FORMAT, review=Review.load().identity, prior=digest(PRIOR.read_bytes()),
                design=digest((STUDY / "PROJECT.md").read_bytes()),
                host=digest((ROOT / "review/preparation.sha256").read_bytes()))


def workload(cases, controls, arm):
    """Predict every receipt, refusal, proposal hit and piece of kernel work before timing."""
    if arm != "A":
        for role in ROLES:
            yield dict(step="prepare", role=role, modules=34)
    for name in ORDER:
        case, control = cases[name], controls[name]
        work = dict(kernel=control["kernel"], recipes=[])
        if arm == "C" and name != "original":
            work.update(recipes=control["recipes"], changes=control["impact"]["changes"])
            if name == "format":
                work["changes"] = dict(work["changes"], Board="source")
        yield dict(step="issue", edit=name, work=work, **case)
        if case["code"] == 0:
            yield dict(step="deliver", edit=name, packet=case["packet"], size=case["size"])
            yield dict(step="audit", edit=name, work=dict(kernel=None, recipes=[]), **case)


def call(command, *inputs, prepared=None):
    cli, flags = (PREPARED, prepared) if prepared else (CLI, ["--json"])
    run = subprocess.run([sys.executable, "-ISB", cli, command, *inputs, *flags], capture_output=True,
                         stdin=subprocess.DEVNULL, timeout=600)
    require(run.returncode in (0, 1) and run.stdout, (command, run.returncode, run.stderr[-300:]))
    response = decode(run.stdout)
    require(response["code"] == run.returncode, "exit code")
    return response


def decision(response, packet, audit):
    """Normalize only the same envelope fields as the published project trial."""
    code = response["code"]
    require(response["approved"] is (code == 0) and response["mode"] == ("audit-project" if audit else "project"),
            "mode or approval")
    result = dict(selection=response["selection_sha256"], project=response["project_sha256"],
                  work=response.pop("work"), code=code)
    if code:
        require(not audit and response["status"] == "REJECTED" and not os.path.lexists(packet),
                "unexpected refusal or issued file")
    else:
        data = packet.read_bytes()
        require(response.pop("bundle_sha256") == digest(data) and
                response["status"] == ("AUDITED" if audit else "ACCEPTED"), "receipt")
        response.update(mode="project", status="ACCEPTED")
        result.update(packet=digest(data), size=len(data))
    return dict(result, report=digest(canonical(response)))


@contextmanager
def temporary():
    with TemporaryDirectory() as tmp:
        try:
            yield Path(tmp)
        finally:
            for root, _, _ in os.walk(tmp):
                Path(root).chmod(0o700)


def series(arm, temp):
    cases, controls = reference()
    expected = iter(workload(cases, controls, arm))
    issuer, receiver = (list(materialize(temp / role)) for role in ROLES)
    approval = Review.load().identity
    options = dict.fromkeys(ROLES)
    events = []

    def step(begin, **record):
        require(canonical(record) == canonical(next(expected)), (arm, record.get("edit"), record["step"], record))
        events.append(dict(start=begin-start, end=monotonic_ns()-start, record=record))

    start = monotonic_ns()
    if arm != "A":
        pins = set()
        for role in ROLES:
            begin = monotonic_ns()
            flags = ["--build", temp / ("local-" + role), "--profiles", "project", "--review", approval]
            setup = call("prepare", prepared=flags)
            pin = setup["pin"]
            require(setup["status"] == "PREPARED" and not setup["approved"] and pin not in pins, role)
            pins.add(pin)
            options[role] = [*flags, "--pin", pin]
            step(begin, step="prepare", role=role, modules=setup["modules"])
    for send, receive in zip(issuer, receiver, strict=True):
        begin = monotonic_ns()
        name = send.label
        out = send.source.with_suffix(".vproof")
        args = ["--expect", send.expect, "--bundle", out]
        if arm == "C" and name != "original":
            args.extend(["--reuse", issuer[0].source.with_suffix(".vproof")])
        response = call("project", send.source, *args, prepared=options["author"])
        step(begin, step="issue", edit=name, **decision(response, out, False))
        if response["code"]:
            continue
        begin = monotonic_ns()
        packet = receive.source.with_suffix(".vproof")
        shutil.copyfile(out, packet)
        data = packet.read_bytes()
        step(begin, step="deliver", edit=name, packet=digest(data), size=len(data))
        begin = monotonic_ns()
        reply = call("audit-project", packet, "--source", receive.source, "--expect", receive.expect,
                     prepared=options["reader"])
        step(begin, step="audit", edit=name, **decision(reply, packet, True))
    require(next(expected, None) is None, "incomplete workload")
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(arm=arm, events=events, child_maxrss=usage.ru_maxrss,
                child_cpu_us=round(1e6 * (usage.ru_utime + usage.ru_stime)))


def collect(path):
    inputs = study()
    with temporary() as work:
        require(canonical(baseline(work)) == canonical(reference()[0]), "inline replay differs from reference")
    with path.open("xb") as f:
        def save(record):
            f.write(canonical(dict(record, id=digest(canonical(record)))) + b"\n")
            f.flush()

        save(dict(**inputs, os=platform.system(), arch=platform.machine(), python=platform.python_version()))
        for i, order in enumerate(ORDERS, 1):
            for arm in order:
                print(i, arm, flush=True)
                try:
                    require(inputs == study(), "study inputs changed")
                    output = subprocess.check_output([sys.executable, "-ISB", __file__, "--arm", arm], timeout=2400)
                    require(inputs == study(), "study inputs changed during run")
                    save(dict(round=i, **decode(output)))
                except Exception as exc:
                    save(dict(round=i, arm=arm, failed=type(exc).__name__))
                    raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--collect", type=Path)
    args.add_argument("--arm", choices="ABC", help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.arm:
        with temporary() as tmp:
            print(canonical(series(options.arm, tmp)).decode("ascii"))
    else:
        collect(options.collect)
