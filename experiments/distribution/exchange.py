"""Issue from a clean verifier or audit a different machine's packets offline."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "experiments/application"
ESCAPE = ROOT / "experiments/handoff/escape"
sys.path.insert(0, str(STUDY / "registry"))
from components import images


def tasks(work, escape=False):
    """The receiving checkout selects every source, image, import and question."""
    changes = ROOT / "contracts/changes"
    for app in ("join", "registry"):
        questions = STUDY / app
        for version in ("base", "one"):
            source = STUDY / "submissions" / f"{app}-ent-{version}" / "proof.ent"
            yield f"{app}-{version}", dict(source=source, expect=questions / version / "goal.json")
        yield app + "-map", dict(source=changes / (app + "-map.json"), claim="preserve",
                                 expect=questions / "one/goal.json",
                                 previous_expect=questions / "base/goal.json")
        yield app + "-conflict", dict(source=changes / (app + "-conflict.json"), claim="conflict",
                                      expect=questions / "two/goal.json")
    for project in ("literals", "address"):
        yield project, dict(project=ROOT / "contracts" / project / "project.json",
                            expect=ROOT / "goals" / project / "roots.json")
    if escape:
        yield "bank", dict(source=ESCAPE / "Digit.ent", expect=ESCAPE / "bank.json")
        for name in ("reverse", "exact"):
            yield name, dict(source=ESCAPE / f"{name}-conflict.json", claim="conflict",
                             expect=ESCAPE / f"{name}.json")
        yield "escaped", dict(project=ESCAPE / "codebook/author/project.json",
                              expect=ESCAPE / "codebook/reviewer/roots.json")
    for image in images(work):
        yield image.stem, dict(source=ROOT / "contracts/filter" / (image.stem + ".ent"),
                               expect=ROOT / "goals/filter" / (image.stem + ".json"), artifact=image)


def require(test, context):
    if not test:
        raise ValueError(context)


def run(args, work):
    print(platform.system(), platform.machine(), sys.version.split()[0], args.action, args.review)
    home = work / "home"
    home.mkdir(mode=0o700)
    env = dict(HOME=str(home), TMPDIR=str(work), PATH="")
    python = [sys.executable, "-ISB"]
    kit = args.installed or work / "kit"

    def execute(command, data=None):
        p = subprocess.run(python + command, input=data, cwd=home, env=env,
                           capture_output=True, timeout=900)
        if p.returncode:
            raise ValueError((p.stdout[-1800:], p.stderr[-1800:]))
        return p.stdout

    def installer(action):
        output = execute([ROOT / "tools/install.py", action, kit, "--review", args.review])
        print(output.decode().strip())

    installer("check" if args.installed else "install")
    cli = kit / "bin/entalith"
    common = ["--json", "--lean-prefix", args.lean_prefix]
    imports = ["--imports", args.imports]
    cases = dict(tasks(work, args.escape))
    packets = {name: args.folder / (name + ".vproof") for name in cases}
    inventories = [STUDY, ESCAPE] if args.escape else [STUDY]
    pins = {}
    for inventory in inventories:
        for line in (inventory / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split()
            if name.endswith(".vproof"):
                require(name not in pins, "repeated packet")
                pins[name] = digest
    require(set(pins) == {p.name for p in packets.values()}, "wrong packet inventory")
    if args.action == "issue":
        args.folder.mkdir(mode=0o700)
        data = b"".join(json.dumps(dict(spec, bundle=packets[name]), default=str).encode() + b"\n"
                        for name, spec in cases.items())
        lines = execute([cli, "session", *common, *imports], data).splitlines()
        for seq, (raw, name) in enumerate(zip(lines, cases, strict=True), 1):
            reply = json.loads(raw)
            require(reply["sequence"] == seq and reply["closed"] is False, name)
            check(packets[name], reply["report"], args.review)
            require(reply["report"]["bundle_sha256"] == pins[packets[name].name], "unexpected issue")
    else:
        require(set(args.folder.glob("*.vproof")) == set(packets.values()), "unexpected packet set")
        for name, spec in cases.items():
            packet = packets[name]
            require(not packet.is_symlink() and packet.is_file()
                    and packet.stat().st_size < 16_777_216
                    and sha256(packet.read_bytes()).hexdigest() == pins[packet.name], packet.name)
            mode = "audit-project" if "project" in spec else "audit"
            command = [cli, mode, packet, *common]
            if name == "address":
                command.extend(imports)
            for key, value in spec.items():
                option = "source" if key == "project" else key.replace("_", "-")
                command.extend(["--" + option, value])
            # A new process, workspace and kernel per audit. No session reuse.
            report = json.loads(execute(command))
            require(report["status"] == "AUDITED", name)
            check(packet, report, args.review)
    installer("check")
    require(not any(home.iterdir()), "unexpected home state")
    print(len(cases), "packets", args.action)


def check(packet, report, review):
    digest = sha256(packet.read_bytes()).hexdigest()
    require(report["approved"] is True and report["review_sha256"] == review
            and report["bundle_sha256"] == digest and report["policy"] == "strict-constructive",
            packet.name)
    print(digest, packet.name, report["status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("issue", "audit"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--installed", type=Path, help="check an extracted verifier before and after use")
    parser.add_argument("--escape", action="store_true", help="include four development packets")
    parser.add_argument("--review", required=True)
    parser.add_argument("--lean-prefix", required=True, type=Path)
    parser.add_argument("--imports", required=True, type=Path)
    args = parser.parse_args()
    args.folder = args.folder.absolute()
    if args.installed is not None:
        args.installed = args.installed.absolute()
    args.lean_prefix = args.lean_prefix.resolve(strict=True)
    args.imports = args.imports.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="exchange-") as tmp:
        run(args, Path(tmp).resolve())
