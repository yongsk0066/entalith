"""Cross the earlier source installation and the development checkout, then roll back."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from evidence import BUNDLE_FORMAT, STATUSES
from goals import CLAIMS, canonical, decode
from install import approved, check, require
from profiles import Registry
from project_files import PROJECT, READS, ROOTS, SCOPED, Selection
from project_packet import FORMAT as PROJECT_FORMAT

API = decode((HERE / "interfaces.json").read_bytes())
APP = Path("experiments/application")
PIN = API["review_sha256"]


def check_interface(api, files):
    profiles = Registry.read(files).entries
    observed = dict(
        format="entalith.interfaces/1", status="development",
        proof=BUNDLE_FORMAT, project_proof=PROJECT_FORMAT,
        selection=dict(project=PROJECT, exact_roots=ROOTS, roots=SCOPED, scope=READS),
        single_profiles=sorted(p.name for p in profiles if p.verifier),
        project_profiles=sorted(p.name for p in profiles if p.project),
        observation_claims=sorted(CLAIMS),
        exit_codes={"approved" if code == 0 else status.lower(): code
                    for code, status in enumerate(STATUSES)},
    )
    for field, value in observed.items():
        require(canonical(api.get(field)) == canonical(value), ("incompatible interface", field))


def invoke(script, *args, code=0, json_output=True):
    run = subprocess.run([sys.executable, "-ISB", script, *args], capture_output=True, timeout=600)
    require(run.returncode == code, (args, run.returncode, run.stdout[-600:], run.stderr[-300:]))
    if json_output:
        msg = decode(run.stdout)
        status = "AUDITED" if code == 0 and args[0] in ("audit", "audit-project") else STATUSES[code]
        require(type(msg["code"]) is int and msg["code"] == code and msg["status"] == status
                and msg["approved"] is (code == 0), "report and exit disagree")
        return msg


def install(root, target):
    files = approved(root, PIN)
    check_interface(API, files)
    lake = tomllib.loads(files["lakefile.toml"].decode())
    lock = tomllib.loads(files["review/inputs.toml"].decode())
    require(lake["version"] == API["verifier"] and lake["license"] == API["license"]
            and lake["licenseFiles"] == ["LICENSE-APACHE", "LICENSE-MIT"]
            and all(files[name] for name in lake["licenseFiles"]), "package version or notices")
    require(lock["policy"] == API["policy"] and lock["lean_commit"] == API["lean_commit"],
            "review profile")
    invoke(root / "tools/install.py", "install", target, "--review", PIN, json_output=False)
    check(target, files)
    return files


def permissions(folder, old, new, common):
    """Change only the read permission while keeping questions, names and source fixed."""
    src = ROOT / "contracts/board/project.json"
    goals = folder / "board"
    shutil.copytree(ROOT / "goals/board", goals)
    exact, scoped = goals / "roots.json", goals / "scoped.json"
    grant = goals / "reads.scope.json"
    left = decode(exact.read_bytes())
    names = left["modules"]

    def allow(modules):
        grant.write_bytes(canonical(dict(format=READS, modules=modules)))

    allow(names)
    a, b = Selection.read(exact), Selection.read(scoped)
    require(a.questions() == b.questions() and set(a.scope.modules) == set(b.scope.modules)
            and a.scope.exact and not b.scope.exact and a.identity != b.identity, "permission control")
    prior = folder / "ordered.vproof"
    fresh = folder / "permitted.vproof"

    def issue(kit, question, destination):
        report = invoke(kit / "bin/entalith", "project", src, "--expect", question,
                        "--bundle", destination, *common)
        require(report["bundle_sha256"] == sha256(destination.read_bytes()).hexdigest(), "issued bytes")
        return report

    sent = issue(old, exact, prior)
    updated = issue(new, scoped, fresh)
    require(sent["project_sha256"] == updated["project_sha256"]
            and sent["modules"] == updated["modules"]
            and sent["selection_sha256"] == a.identity and updated["selection_sha256"] == b.identity
            and sent["bundle_sha256"] != updated["bundle_sha256"], "different scope or derivation")

    def receive(kit, packet, question, report, reason=None):
        reply = invoke(kit / "bin/entalith", "audit-project", packet, "--source", src,
                       "--expect", question, *common, code=1 if reason else 0)
        if reason:
            require(reason in reply["reason"], reply["reason"])
        else:
            for key in ("bundle_sha256", "selection_sha256", "project_sha256", "modules", "policy", "lean"):
                require(canonical(reply[key]) == canonical(report[key]), ("changed on receipt", key))

    changed = "packet differs from the independent root selection"
    receive(new, prior, scoped, None, changed)
    receive(old, fresh, exact, None, changed)
    exact.write_bytes(canonical(dict(left, modules=names[::-1])))
    receive(new, prior, exact, None, "module names or order differ")
    exact.write_bytes(canonical(left))
    allow([*names, "Clock"])
    receive(old, fresh, scoped, None, changed)
    allow([name for name in names if name != "Board"])
    receive(old, fresh, scoped, None, "outside the independent read scope")
    allow(names[::-1])
    receive(old, fresh, scoped, updated)
    receive(new, prior, exact, sent)
    print("Board permissions", a.identity, b.identity, "two issues, five refusals, two crossed audits")


def cross(folder, prefix, prior, packets):
    require(prior != ROOT, "provide an independent prior checkout")
    require((prior / APP / "SHA256SUMS").read_bytes() == (ROOT / APP / "SHA256SUMS").read_bytes(),
            "release inventory changed")
    inventory = {name: digest for digest, name in
                 (line.split() for line in (prior / APP / "SHA256SUMS").read_text().splitlines())}
    old, new = folder / "old", folder / "new"
    files = install(prior, old)
    require(files == install(ROOT, new), "the development verifier needs a separate review")
    print(len(files), "source files identical including notices, review", PIN)
    common = ["--lean-prefix", prefix, "--json"]
    permissions(folder, old, new, common)
    for name in ("join-one", "literals"):
        project = name == "literals"
        issue, audit = ("project", "audit-project") if project else ("verify", "audit")
        fmt = API["project_proof" if project else "proof"]
        if project:
            src = Path("contracts/literals/project.json")
            goal = Path("goals/literals/roots.json")
            other = Path("goals/board/roots.json")
            require(json.loads((ROOT / src).read_bytes())["format"] == API["selection"]["project"]
                    and json.loads((ROOT / goal).read_bytes())["format"] == API["selection"]["roots"],
                    "selection schema")
        else:
            src = APP / "submissions/join-ent-one/proof.ent"
            goal = APP / "join/one/goal.json"
            other = APP / "join/base/goal.json"
        issued, received = [], []
        for kit, author, recipient, questions in ((old, prior, new, ROOT), (new, ROOT, old, prior)):
            path = folder / f"{name}-{kit.name}.vproof"
            report = invoke(kit / "bin/entalith", issue, author / src, "--expect", author / goal,
                            "--bundle", path, *common)
            digest = sha256(path.read_bytes()).hexdigest()
            require(digest == report["bundle_sha256"] == inventory[name + ".vproof"] and
                    json.loads(path.read_bytes())["format"] == fmt, "incompatible reissue")
            issued.append(report)
            reply = invoke(recipient / "bin/entalith", audit, path, "--source", questions / src,
                           "--expect", questions / goal, *common)
            require(reply["status"] == "AUDITED" and reply["bundle_sha256"] == digest
                    and reply["review_sha256"] == PIN, "crossed audit")
            received.append(reply)
            if kit == old:
                require(path.read_bytes() == (packets / (name + ".vproof")).read_bytes(), "packet drift")
                earlier = path
            else:
                require(path.read_bytes() == earlier.read_bytes(), "different packet bytes")
        require(canonical(issued[0]) == canonical(issued[1])
                and canonical(received[0]) == canonical(received[1]), "full reports differ")

        def refuse(packet, expected, code, message, *, command=audit, candidate=new):
            for kit, tree in ((old, prior), (candidate, ROOT)):
                report = invoke(kit / "bin/entalith", command, packet, "--expect", tree / expected,
                                *common, code=code)
                require(message in report["reason"], report["reason"])

        refusal = ("packet differs from the independent root selection" if project else
                   "bundled goal differs from the independent goal")
        refuse(earlier, other, 1, refusal)
        for key in ("format", "review_sha256", "lean", "policy"):
            data = json.loads(earlier.read_bytes())
            if key == "format":
                data["format"] = "entalith.proof/99"
                message = ("expected project packet " if project else "expected bundle format ") + fmt
            else:
                field = "lean_commit" if key == "lean" and not project else key
                data["report" if project else "assumptions"][field] = "0" * 64
                message = ("different review, policy or toolchain" if project else
                           "different review" if key == "review_sha256" else "toolchain or policy")
            invalid = folder / f"{name}-{key}.vproof"
            invalid.write_bytes(canonical(data))
            refuse(invalid, goal, 3 if key == "format" else 1, message)
        # An incomplete replacement never writes to the old tree.
        (new / "bin/entalith").unlink()
        try:
            check(new, files)
        except ValueError:
            pass
        else:
            raise ValueError("incomplete installation")
        check(old, files)
        rollback = invoke(old / "bin/entalith", audit, earlier, "--source", prior / src,
                          "--expect", prior / goal, *common)
        require(canonical(rollback) == canonical(received[0]), "rollback differs")
        # Discard the failed installation. Keep each role's installation separate.
        new = folder / f"restored-{name}"
        require(files == install(ROOT, new), "reinstallation failed")
        print(name, fmt, "two issues, crossed replies, ten refusals, rollback", digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--packets", type=Path, required=True)
    parser.add_argument("--lean-prefix", type=Path, required=True)
    options = parser.parse_args()
    with TemporaryDirectory() as directory:
        cross(Path(directory), options.lean_prefix.resolve(),
              options.prior.resolve(), options.packets.resolve())
