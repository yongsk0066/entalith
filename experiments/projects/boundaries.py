"""Interleave a project with changes to subjects outside its profile."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import HERE, ROOT, canonical, cases
from matrix import (Review, ReviewError, Submission, build, digest, installation, issue, packet,
                    publish, require)
import evidence
from goals import OBSERVATION
from review_session import ReviewSession
sys.path[:0] = [str(ROOT / k) for k in ("tests", "experiments/session", "experiments/wasm")]
from check import changes
from contract_cases import cases as corpus, image_bytes
from images import neighbor


def groups(review):
    by_name = {c.name: c for c in corpus(review, False, image_bytes(review), neighbor())}
    for names in (("recovery", "stale-epoch"),
                  ("neighbor", "wasm-abi", "wasm-build", "relabeled", "wasm-rollback",
                   "wasm-grow", "wasm-magic", "wasm-trailing-zero", "wasm-data", "wasm-new-byte")):
        yield [(n, by_name[n].submission, evidence.STATUSES[by_name[n].code],
                by_name[n].reason) for n in names]
    yield list(changes())


def mismatch(review, original, previous, item):
    expected = ("independent goal" if item.goal != original.goal else
                "supplied source" if item.source != original.source else "supplied artifact")
    try:
        evidence.Packet.read(review, item.goal, previous, source=item.source, artifact=item.artifact)
    except ReviewError as error:
        require(expected in str(error), (str(error), expected))
        return expected
    raise AssertionError("old packet admitted")


def incompatible(read, *args):
    try:
        read(*args)
    except ValueError:
        return
    raise AssertionError("wrong format admitted")


def study():
    base = next(cases())
    review = Review.load()
    profile = review.profiles.select("observation", OBSERVATION)
    session = ReviewSession(review, installation(None, review))
    results = {}
    with session.request() as ws:
        before, _, previous = issue(ws, Submission(base.selected, base.project))
        initial = ws.build
    for group in groups(review):
        # Bind every change to a new cold result. Only compiler products
        # may be restored here. No project hint applies to these requests.
        with build(review) as cold:
            references = evidence.run(cold, [r[1] for r in group], aggregate=True)
        original = group[0][1]
        first = evidence.pack(original, references[0])
        incompatible(packet.envelope, first)
        incompatible(evidence.Packet.read, review, original.goal, previous)
        for i, ((label, item, status, reason), reference) in enumerate(zip(group, references, strict=True)):
            with session.request() as ws:
                actual, = evidence.run(ws, [item])
                driver = profile.verifier if item.goal.target == profile.name else "language.Main"
                library = item.request(review)["review"]["moduleName"]
                selected = set(review.resolve(driver, library)) - {driver}
                require(ws.build.driver == driver and
                        set(ws.build.restored) | set(ws.build.compiled) == selected, label)
            require(canonical(reference) == canonical(actual), label)
            require(actual["status"] == status and reason in actual.get("reason", ""), label)
            require(actual["approved"] == (status == "ACCEPTED"), label)
            if actual["approved"]:
                require(evidence.pack(item, actual) == evidence.pack(item, reference), label)
            stale = mismatch(review, original, first, item) if i else None
            require(label not in results, label)
            results[label] = dict(status=status, old_refusal=stale, reason=actual.get("reason"),
                                  report=digest(canonical(actual)))
        print(group[0][0], len(group), "identical reports")
    with session.request() as ws:
        after, work, reissued = issue(ws, Submission(base.selected, base.project, previous))
        require(initial.compiled == ws.build.restored and not ws.build.compiled, "different restored set")
        require(canonical(before) == canonical(after) and reissued == previous, "project changed")
        require(work["recipes"] == ["Board.reading", "Pulse.tick"], work)
    session.close()
    require(len(results) == 25, "case count")
    return dict(review=review.identity, controls=results, old_refusals=sum(
        row["old_refusal"] is not None for row in results.values()), project=digest(previous))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    publish(HERE / "boundaries.json", study(), p.parse_args().record)
