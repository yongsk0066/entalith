"""Recheck the stopping rule and optionally the selected package against public Git objects."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tomllib

HERE = Path(__file__).resolve().parent


def require(test, detail):
    if not test:
        raise ValueError(detail)


def selection():
    report = json.loads((HERE / "screening.json").read_bytes())
    data = (HERE / "population.tsv").read_bytes()
    require(sha256(data).hexdigest() == report["population_sha256"], "population changed")
    rows = list(csv.DictReader(io.StringIO(data.decode("ascii")), delimiter="\t"))
    require(len(rows) == report["eligible"] and len(report["decisions"]) == 20, "missing candidates")
    order = [(-int(r["downloads"]), r["name"], r["version"]) for r in rows]
    require(order == sorted(order) and len(rows) == len({r["name"] for r in rows}), "noncanonical rank")
    for rank, (entry, row) in enumerate(zip(report["decisions"], rows[:20], strict=True), 1):
        require((rank, row["name"], row["version"], int(row["downloads"])) ==
                (entry["rank"], entry["name"], entry["version"], entry["downloads"]), "rank changed")
        require((entry["decision"] == "Selected") == (rank == 1), "different stopping point")
    package = report["selection"]
    lead = rows[0]
    lock = tomllib.loads((HERE / "registry/Cargo.lock").read_text())
    dependency, = [p for p in lock["package"] if p["name"] == lead["name"]]
    require(lead["version"] == package["tag"] == dependency["version"] and
            dependency["checksum"] == package["sha256"], "different study dependency")
    print(len(rows), "ranked entries, initial 20 positions, first selected", lead["name"], lead["version"])
    return package


def provenance(package, archive, repository):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", repository, *args])

    commit = package["commit"]
    tag = package["object"]
    raw = archive.read_bytes()
    require(sha256(raw).hexdigest() == package["sha256"], "different crate bytes")
    header = git("cat-file", "tag", tag).decode().splitlines()[:3]
    require(header == ["object " + commit, "type commit", "tag " + package["tag"]], "different tag")
    names = git("ls-tree", "-r", "-z", "--name-only", commit, "--", "src").decode().split("\0")[:-1]
    require(len(names) == package["matching_src_files"], "different source count")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        prefix = "syn-" + package["tag"] + "/"
        sources = [m.name[len(prefix):] for m in tar if m.name.startswith(prefix + "src/") and m.isfile()]
        require(sorted(sources) == sorted(names), "different source inventory")

        def data(name):
            entry = tar.getmember(prefix + name)
            require(entry.isfile(), name)
            return tar.extractfile(entry).read()

        require(json.loads(data(".cargo_vcs_info.json"))["git"]["sha1"] == commit, "wrong revision")
        require(sha256(data("Cargo.lock")).hexdigest() == package["upstream_lock_sha256"], "upstream lock")
        for name in names:
            require(data(name) == git("cat-file", "blob", commit + ":" + name), name)
    print(len(names), "packaged source files match the tagged commit", commit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="the compressed registry package")
    parser.add_argument("--repo", type=Path, help="Git repository containing the pinned tag object")
    args = parser.parse_args()
    if bool(args.package) != bool(args.repo):
        parser.error("use --package and --repo together")
    chosen = selection()
    if args.package:
        provenance(chosen, args.package, args.repo)
