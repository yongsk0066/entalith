"""Choose questions, evidence and review variants independently at both installations."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "distribution")]
from compatibility import API, PIN, ROOT, canonical, check, install, invoke, require
import exchange


def source_edit(spec, folder):
    if "project" in spec:
        src = spec["project"]
        shutil.copytree(src.parent, folder)
        path = folder / (json.loads(src.read_bytes())["modules"][0]["name"] + ".ent")
        result = dict(spec, project=folder / src.name)
    else:
        folder.mkdir()
        path = folder / spec["source"].name
        shutil.copyfile(spec["source"], path)
        result = dict(spec, source=path)
    with path.open("ab") as handle:
        handle.write(b"\n")
    return result


def challenges(folder, packets, choices):
    """At the end of each row check a genuine packet in a new process."""
    for tag, selected in choices.items():
        path = packets / f"{tag}.vproof"
        project = "project" in selected
        for other, request in choices.items():
            if other != tag:
                same = project == ("project" in request)
                yield tag, other, "goal" if same else "format", path, request
        changed = source_edit(selected, folder / tag)
        yield tag, tag, "source", path, changed
        data = json.loads(path.read_bytes())
        data["report" if project else "assumptions"]["policy"] = "different"
        altered = folder / f"{tag}.vproof"
        altered.write_bytes(canonical(data))
        yield tag, tag, "policy", altered, selected
        if "previous_expect" in selected:
            yield tag, tag, "earlier", path, dict(selected, previous_expect=selected["expect"])
        if "artifact" in selected:
            other = "retain" if tag == "equal" else "equal"
            yield tag, tag, "artifact", path, dict(selected, artifact=choices[other]["artifact"])
        elif not project:
            different = selected.copy()
            if different.pop("claim", None) is None:
                different.update(claim="conflict")
            different.pop("previous_expect", None)
            yield tag, tag, "claim", path, different
        # Keep the reader and grammar, change policy and source together.
        yield tag, tag, "combined", altered, changed
        yield tag, tag, "valid", path, selected


def run(args, temp):
    packets = args.packets.resolve()
    choices = dict(exchange.tasks(temp, True))
    expected = {}
    for source in (exchange.STUDY, exchange.ESCAPE):
        for line in (source / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split()
            if name.endswith(".vproof"):
                require(name not in expected, "duplicate entry")
                expected[name] = digest
    require(set(expected) == {name + ".vproof" for name in choices}, "incorrect set of packets")
    for name, digest in expected.items():
        path = packets / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size < 16_777_216
                and sha256(path.read_bytes()).hexdigest() == digest, name)
    sides = [temp / "prior", temp / "development"]
    prior = args.prior.resolve()
    require(prior != ROOT, "separate checkouts required")
    files = install(prior, sides[0])
    require(files == install(ROOT, sides[1]), "separate review required")
    counts, results = Counter(), []
    for tag, goal, kind, packet, spec in challenges(temp, packets, choices):
        verb = "audit-project" if "project" in spec else "audit"
        cmd = [verb, packet, "--lean-prefix", args.lean_prefix, "--json"]
        if goal == "address":
            cmd.extend(["--imports", args.imports])
        for key, value in spec.items():
            label = "source" if key == "project" else key.replace("_", "-")
            cmd.extend(["--" + label, value])
        code = 0 if kind == "valid" else 3 if kind == "format" else 1
        replies = [invoke(side / "bin/entalith", *cmd, code=code) for side in sides]
        reply, other = replies
        require(canonical(reply) == canonical(other), (tag, goal, kind, "cross-version disagreement"))
        require(reply["review_sha256"] == PIN and reply["bundle_sha256"] == sha256(packet.read_bytes()).hexdigest(),
                (tag, goal, kind, "packet or review identity"))
        require(reply["status"] == {0: "AUDITED", 1: "REJECTED", 3: "INVALID"}[code],
                (tag, goal, kind, reply["status"]))
        reason = reply.get("reason", "")
        if kind in ("goal", "claim", "earlier"):
            require("independent goal" in reason or "independent root" in reason, reason)
        if kind in ("policy", "combined"):
            require("policy" in reason, reason)
        if kind in ("source", "artifact"):
            require("differs from the supplied" in reason, reason)
        if kind == "format":
            require("requires exactly" in reason, reason)
        if kind == "valid":
            checked = [m["report"] for m in reply["modules"]] if verb == "audit-project" else [reply]
            require(reply["policy"] == API["policy"] and reply["lean"] == API["lean_commit"]
                    and all(set(m["axioms"]) <= {"propext", "Quot.sound"} for m in checked), "policy")
            print(tag, "OK", flush=True)
        counts[kind] += 1
        results.append([tag, goal, kind, code, sha256(canonical(reply)).hexdigest()])
    require(counts == dict(valid=16, format=78, goal=162, policy=16, combined=16, source=16,
                           artifact=2, earlier=2, claim=11), counts)
    for side in sides:
        check(side, files)
    print("Counts per installation", dict(counts))
    print(len(results), "per installation. Ordered report digest", sha256(canonical(results)).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prior", "packets", "lean-prefix", "imports"):
        parser.add_argument("--" + name, type=Path, required=True)
    options = parser.parse_args()
    with TemporaryDirectory() as directory:
        run(options, Path(directory))
