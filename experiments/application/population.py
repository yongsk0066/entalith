"""Rank the frozen public crate population without extracting or building any crate."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile


DAY = datetime(2026, 12, 16, tzinfo=timezone.utc)
SLUGS = {"encoding", "parser-implementations", "compression"}
TABLES = {"categories", "crates_categories", "crates", "versions", "crate_downloads"}
STABLE = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?")


def utc(value):
    instant = datetime.fromisoformat(value)
    if instant.tzinfo is None:
        raise ValueError("missing registry time zone")
    return instant.astimezone(timezone.utc)


def rows(stream, names):
    table = csv.reader((line.decode("utf-8") for line in stream), strict=True)
    header = next(table)
    indices = [header.index(key) for key in names.split()]
    for fields in table:
        if len(fields) != len(header):
            raise ValueError("incomplete registry row")
        yield tuple(fields[i] for i in indices)


def rank(archive):
    """Join tables by numeric ID only. No dependence on row or tar member order."""
    csv.field_size_limit(16 * 1024 * 1024)
    seen = set()
    names, categories, counts, versions = {}, {}, {}, {}
    links = []
    metadata = None
    with gzip.open(archive, "rb") as raw, tarfile.open(fileobj=raw, mode="r|", bufsize=1 << 20) as tar:
        for member in tar:
            path = Path(member.name)
            key = path.stem
            if path.name == "metadata.json":
                if metadata is not None or not member.isfile() or member.size > 1 << 20:
                    raise ValueError("invalid metadata")
                metadata = json.load(tar.extractfile(member))
                if utc(metadata["timestamp"]).date() != DAY.date():
                    raise ValueError("wrong dump day")
                continue
            if key not in TABLES or path.parent.name != "data" or path.suffix != ".csv":
                continue
            if key in seen or not member.isfile():
                raise ValueError(f"invalid table {key}")
            seen.add(key)
            stream = tar.extractfile(member)
            if key == "categories":
                for code, slug in rows(stream, "id slug"):
                    if slug in SLUGS:
                        categories[int(code)] = slug
            elif key == "crates_categories":
                links = [(int(crate), int(cat)) for crate, cat in rows(stream, "crate_id category_id")]
            elif key == "crates":
                for code, name, url in rows(stream, "id name repository"):
                    if url.strip():
                        names[int(code)] = name, url
            elif key == "crate_downloads":
                counts = {int(k): int(v) for k, v in rows(stream, "crate_id downloads")}
            elif key == "versions":
                for code, version, stamp, yanked in rows(stream, "crate_id num created_at yanked"):
                    match = STABLE.fullmatch(version)
                    if yanked == "t" or not match:
                        continue
                    if yanked != "f":
                        raise ValueError("unexpected yanked flag")
                    time = utc(stamp)
                    if time >= DAY:
                        continue
                    index = int(code)
                    # Minimize the key. Use exact timedelta arithmetic for timestamp ties.
                    choice = (DAY - time, tuple(-int(n) for n in match.groups()), version)
                    if index not in versions or choice < versions[index]:
                        versions[index] = choice
    if metadata is None or seen != TABLES or set(categories.values()) != SLUGS:
        raise ValueError("incomplete snapshot")
    eligible = {crate for crate, cat in links if cat in categories} & names.keys() & versions.keys()
    ranking = [(names[k][0], versions[k][2], counts.get(k, 0), names[k][1]) for k in eligible]
    ranking.sort(key=lambda item: (-item[2], item[0], item[1]))
    return metadata, ranking


def population(ranking):
    result = ["name\tversion\tdownloads\n"]
    for name, version, count, _ in ranking:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or count < 0:
            raise ValueError("invalid registry name or count")
        result.append(f"{name}\t{version}\t{count}\n")
    return "".join(result).encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    parser.add_argument("--expect", required=True, help="expected SHA-256 of the compressed dump")
    parser.add_argument("--out", type=Path, help="write the ranking to a new TSV instead of comparing")
    args = parser.parse_args()
    with args.dump.open("rb") as archive:
        if hashlib.file_digest(archive, "sha256").hexdigest() != args.expect:
            raise SystemExit("wrong database dump digest")
    metadata, ranking = rank(args.dump)
    data = population(ranking)
    if args.out:
        with args.out.open("xb") as dest:
            dest.write(data)
    elif data != Path(__file__).with_name("population.tsv").read_bytes():
        raise SystemExit("different population or ordering")
    print(metadata["timestamp"], len(ranking), hashlib.sha256(data).hexdigest())
    print(json.dumps(ranking[:20], ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
