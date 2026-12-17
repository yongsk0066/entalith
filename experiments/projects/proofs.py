"""Compare algebraic proposals with enumeration and replay independent proofs."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import reduce
from itertools import product
import json
from operator import xor
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matrix import HERE, ROOT, build, canonical, publish, require
from replay import call

FLAGS = ["-DautoImplicit=false", "-DwarningAsError=true"]


def study(ws, name, *args):
    script = ws.work / f"{name}.lean"
    script.write_bytes((HERE / script.name).read_bytes())
    return call([ws.lean, *FLAGS, "--run", script.name, *args], ws.work, ws.env, timeout=420)


def replay(ws):
    ws.stage("language.CodebookTerms")
    ws.stage("language.AddressTerms")
    ws.compile({f"experiments.projects.{name}": (HERE / f"{name}.lean").read_bytes()
                for name in ("Fork", "Ground", "Readback", "TableReadback", "AddressReadback", "Decisions")}, main=None)
    names = ["board/Alarm", "board/Service", "board/Pulse", "repaired/Service"]
    result = json.loads(study(ws, "Replay", *(ROOT / f"goals/{n}.json" for n in names)))
    require(result["theorems"] == 13 and result["goals"] == 4 and result["refused"] == 12
            and result["axioms"] == ["propext", "Quot.sound"], result)
    translation = result["translation"]
    require(translation["theorems"] == 6 and translation["axioms"] == ["propext"], translation)
    book = result["codebook"]
    require(book["theorems"] == 5 and book["axioms"] == ["propext"], book)
    address = result["address"]
    require(address["theorems"] == 4 and address["axioms"] == ["propext"], address)
    evidence = result["evidence"]
    require(evidence["theorems"] == 3 and evidence["axioms"] == ["propext"], evidence)
    return result


def apply(rows, value):
    return sum(((r & value).bit_count() % 2) << i for i, r in enumerate(rows))


def combine(rows, mask):
    return reduce(xor, (row for i, row in enumerate(rows) if mask >> i & 1), 0)


def examples():
    # Truth from all four assignments, independent of pivot order.
    for a, b, rhs, row, offset in product(range(4), range(4), range(4), range(4), range(2)):
        allowed = {x for x in range(4) if apply([a, b], x) == rhs}
        outputs = {apply([row], x) ^ offset for x in allowed}
        yield dict(epoch=0, branch=7, inputs=2, equations=[a, b], rhs=rhs,
                   project=dict(rows=[row], offset=offset)), outputs
    # Construct known wide systems. The lower 16 columns contain an
    # identity matrix. The 16 free columns include the highest input bit.
    rng = Random(17)
    for i in range(32):
        rows = [(rng.getrandbits(16) << 16) | (1 << j) for j in range(16)]
        masks = [rng.getrandbits(16) for _ in rows]
        rhs = rng.getrandbits(16)
        offset = rng.getrandbits(16)
        projection = [combine(rows, m) for m in masks]
        subject = dict(epoch=2**32-1, branch=i, inputs=32, equations=rows, rhs=rhs,
                       project=dict(rows=projection, offset=offset))
        answer = apply(projection, rhs) ^ offset
        yield subject, {answer}
        # Two feasible inputs differ on the last bit. Preserve all
        # equations by correcting the low bits.
        other = (1 << 31) | (rhs ^ apply(rows, 1 << 31))
        altered = [projection[0] ^ (1 << 31), *projection[1:]]
        require(apply(rows, other) == rhs and (apply(altered, other) ^ offset) == answer ^ 1, i)
        yield dict(subject, project=dict(rows=altered, offset=offset)), {answer, answer ^ 1}
        repeated = [*rows[:15], rows[0]]
        inconsistent = (rhs & 32767) | ((1 - (rhs & 1)) << 15)
        yield dict(subject, equations=repeated, rhs=inconsistent), set()


def oracle(ws):
    inputs = list(examples())
    path = ws.work / "systems.json"
    path.write_bytes(canonical([s for s, _ in inputs]))
    results = study(ws, "Oracle", path)
    counts = {2: Counter(), 32: Counter()}
    for (s, truth), line in zip(inputs, results.splitlines(), strict=True):
        data = json.loads(line)
        n = s["inputs"]
        stats = counts[n]
        stats["proposals"] += data["proposals"]
        stats["canonical_hits"] += data["hits"]
        r = data["recipe"]
        if len(truth) == 1:
            require(r and r["subject"] == s and r["value"] in truth, s)
            require(0 <= r["input"] < 1 << n and apply(s["equations"], r["input"]) == s["rhs"], s)
            require([combine(s["equations"], m) for m in r["mix"]] == s["project"]["rows"], s)
            require(apply(s["project"]["rows"], r["input"]) ^ s["project"]["offset"] == r["value"], s)
            require(data["hits"] == (2 if n == 2 else 1), s)
            stats["unique"] += 1
        else:
            require(not r and not data["hits"], s)
            require(("not determined" if truth else "contradicts") in data["reason"], data)
            stats["ambiguous" if truth else "empty"] += 1
    require(counts[2] == dict(empty=168, unique=266, ambiguous=78, proposals=512*32 + 266*6,
                              canonical_hits=532), counts[2])
    require(counts[32] == dict(empty=32, unique=32, ambiguous=32, proposals=32*6,
                               canonical_hits=32), counts[32])
    return {str(n): dict(v) for n, v in counts.items()}


def check():
    with build() as ws:
        ws.stage("language.ProjectMain", main=True)
        result = dict(review=ws.review.identity, replay=replay(ws), solver=oracle(ws))
        print(result)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    publish(HERE / "proofs.json", check(), parser.parse_args().record)
