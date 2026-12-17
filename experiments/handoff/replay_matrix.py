"""Compare prepared and clean execution on the thirteen kinds of change.

No result is reused. Only reviewed compiler products may survive a request.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from edits import APP, ROOT, binary, boards, canonical, digest, edit, reviewing, save, traces
from install import approved, install, require
from preparation.store import HOST

REFERENCE = json.loads((HERE / "interfaces.json").read_bytes())["review_sha256"]
PROFILES = "observation,change,project,wasm,sampling"


def call(command, *, timing=False):
    begin = monotonic_ns()
    run = subprocess.run([sys.executable, "-ISB", *command], capture_output=True, timeout=600)
    elapsed = monotonic_ns()-begin
    require(run.returncode in range(4) and run.stdout, (command, run.stderr[-500:]))
    report = json.loads(run.stdout)
    require(type(report["code"]) is int and run.returncode == report["code"], command)
    stamps = dict(elapsed_ns=elapsed)
    if timing:
        stamps.update(json.loads(run.stderr))
        require(0 < stamps["total_ns"] <= elapsed, "invalid timing")
    return report, stamps


class Pair:
    """Give each implementation the same questions, declarations and evidence."""
    def __init__(self, root, folder, profiles, label, output):
        self.cli = root / "bin/entalith"
        self.optimized = root / "bin/entalith-prepared"
        self.review = digest((root / "review/inputs.toml").read_bytes())
        self.folder, self.output = folder, output
        self.options = ["--review", self.review, "--build", folder / ("build-" + label),
                        "--profiles", profiles, "--timing"]
        report, cost = call([self.optimized, "prepare", *self.options], timing=True)
        require(report["status"] == "PREPARED" and not report["approved"], report)
        self.options.extend(["--pin", report["pin"]])
        self.record(label + "/setup", dict(modules=report["modules"], review=self.review), prepared=cost)

    def record(self, label, stable, **clocks):
        print(label, stable.get("status", ""), flush=True)
        print(json.dumps(dict(label=label, result=stable, costs=clocks), sort_keys=True),
              file=self.output, flush=True)

    def compare(self, label, case, *, packet=None, expected=None, reuse=None):
        code = case.expected if expected is None else expected
        if packet:
            args = ["audit-project" if case.project else "audit", packet, "--source", case.source]
        else:
            args = ["project" if case.project else "verify", case.source]
        args.extend(["--expect", case.goal, *case.flags])
        files = [self.folder / f"{label}-{i}.vproof" for i in range(2)]
        commands = [[self.cli, *args, "--json"], [self.optimized, *args, *self.options]]
        if reuse:
            for cmd in commands:
                cmd.extend(["--reuse", reuse])
        if not packet:
            for cmd, filename in zip(commands, files, strict=True):
                cmd.extend(["--bundle", filename])
        (ref, clean), (actual, measured) = [call(cmd, timing=i == 1) for i, cmd in enumerate(commands)]
        require(ref["code"] == code and ref["approved"] is (not code), (label, ref.get("reason"), ref["status"]))
        if canonical(ref) != canonical(actual):
            fields = [key for key in set(ref) | set(actual) if canonical(ref.get(key)) != canonical(actual.get(key))]
            raise AssertionError((label, fields, ref.get("reason"), actual.get("reason")))
        if packet or code:
            require(not any(p.exists() for p in files), label)
        else:
            data = files[0].read_bytes()
            require(data == files[1].read_bytes() and digest(data) == ref["bundle_sha256"], label)
        result = dict(row=case.change, status=ref["status"], response=digest(canonical(ref)))
        for name in ("bundle_sha256", "inputs_sha256", "reason", "goal_sha256", "review_sha256",
                     "manifest_sha256", "selection_sha256", "project_sha256", "sources_sha256", "reuse_sha256"):
            if name in ref:
                result[name] = ref[name]
        self.record(label, result, clean=clean, prepared=measured)
        return ref, files[1] if not code and not packet else None

    def stale_install(self, owner, case):
        opts = list(owner.options)
        opts[1] = self.review
        result, _ = call([self.optimized, "verify", case.source, "--expect", case.goal, *opts], timing=True)
        require(result["code"] == 3 and not result["approved"] and "installation contents" in result["reason"],
                result.get("reason"))


def alternate(temp, original, wide, receipt, out, label):
    """A previously accepted question with a changed proof body, handler or stricter closure."""
    directory = temp / ("test-" + label)
    install(directory, approved(ROOT, REFERENCE))
    for name in HOST:
        path = directory / name
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    reviewing(directory, label)
    # Authorize exactly the test review without re-signing any launcher code.
    inventory = ROOT / "review/preparation.sha256"
    changed = digest((directory / "review/inputs.toml").read_bytes())
    (directory / "review/preparation.sha256").write_text(edit(inventory, REFERENCE, changed), "ascii")
    pair = Pair(directory, temp, "observation", label, out)
    require(pair.review != REFERENCE, "expected an independent review")
    pair.stale_install(original, wide)
    row = {"proof-body": 6, "handler": 7, "strict": 12}[label]
    case = replace(wide, change=row)
    pair.compare(label + "-old", case, packet=receipt, expected=1)
    report, packet = pair.compare(label, case, expected=1 if label == "strict" else 0)
    if label == "strict":
        require("axiom" in report["reason"] and "propext" in report["reason"], report["reason"])
        return
    pair.compare(label + "-receipt", case, packet=packet)
    if label == "handler":
        stale = replace(case, source=APP / "submissions/join-ent-base/proof.ent", goal=APP / "join/one/goal.json")
        refused, _ = pair.compare("handler-reason", stale, expected=1)
        require(refused["reason"].startswith("epoch mismatch"), refused["reason"])


def boundaries(temp, pair, case, packet):
    revised = json.loads(packet.read_bytes())
    revised["format"] = "entalith.proof/99"
    path = save(temp / "format.vproof", revised)
    pair.compare("schema", replace(case, change=13), packet=path, expected=3)
    unavailable = temp / "not-installed"
    for cli, args in ((pair.cli, ["--json"]), (pair.optimized, pair.options)):
        report, _ = call([cli, "verify", case.source, "--expect", case.goal, *args, "--lean-prefix", unavailable])
        require(report["code"] == 3 and not report["approved"], report.get("reason"))
    # Select a real installation again immediately after the failed request.
    pair.compare("restored", replace(case, change=13), packet=packet, expected=0)


def collect(temp, stream):
    common = Pair(ROOT, temp, PROFILES, "current", stream)
    require(common.review == REFERENCE, "wrong review")
    cases = [*boards(temp), *traces(temp), *binary(temp)]
    packets = {}
    for case in cases:
        if case.previous:
            common.compare(case.label + "-old", case, packet=packets[case.previous], expected=1)
        report, packet = common.compare(case.label, case)
        if case.label == "board":
            bad = save(temp / "broken.vproof", b"{")
            common.compare("bad-proposal", replace(case, change=13), reuse=bad, expected=3)
        if packet:
            packets[case.label] = packet
            common.compare(case.label + "-receipt", case, packet=packet)
            if case.label in ("retain", "early"):
                embedded, _ = common.compare(case.label + "-embedded", replace(case, flags=()), packet=packet)
                require(embedded["artifact_origin"] == "embedded", "missing provenance")
        if case.project and case.previous:
            proposed, artifact = common.compare(case.label + "-reuse", case, reuse=packets[case.previous])
            # Compare against the same edit without proposals as well. The
            # proposal log and change report live outside the proof packet.
            def content(result):
                return canonical({k: v for k, v in result.items() if k != "work"})
            require(content(proposed) == content(report), "proposal changed the judgment")
            require("changes" in proposed["work"] and "changes" not in report["work"], "proposal log")
            if packet:
                require(packet.read_bytes() == artifact.read_bytes(), "proposal changed proof bytes")
    first = next(c for c in cases if c.label == "wide")
    for label in ("proof-body", "handler", "strict"):
        alternate(temp, common, first, packets["wide"], stream, label)
    boundaries(temp, common, first, packets["wide"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new raw timing file")
    args = parser.parse_args()
    with TemporaryDirectory() as folder, args.output.open("x") as stream:
        try:
            collect(Path(folder), stream)
        finally:
            for root, _, _ in os.walk(folder):
                Path(root).chmod(0o700)
    rows = [json.loads(line)["result"] for line in args.output.read_text().splitlines()]
    require({row.get("row", 0) for row in rows} == set(range(14)), "incomplete matrix")
    print("All thirteen categories. Result digest", digest(canonical(rows)))


if __name__ == "__main__":
    main()
