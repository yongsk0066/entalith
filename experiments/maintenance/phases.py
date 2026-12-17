"""Locate costs inside a warm advisory preview on the published changes."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import ExitStack, contextmanager
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns as clock
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools"), str(ROOT)]
from costs import APP, checksum, digest_trials, rows
from frontend import Analyzer, Prepared
from goals import Goal, canonical
from meter import require
from repair import affine, change, obstruction
from repair.service import preview
from repairs import order
from replay import PLAN_LIMIT, Review, bounded_read, digest, installation
from server.submission import Runner, Selection

COLUMNS = ("capture", "decode", "model", "prior", "compare", "propose", "candidate", "recheck")
SCHEDULE = [(*task[:3], "discard" if task[3] == "fallback" else task[3])
            for task in order() if task[3] != "previous"]


class Probe:
    """One serial request. Delegate to the service and time disjoint calls."""

    def __init__(self, analyzer, queries):
        self.analyzer = analyzer
        self.queries = list(queries)
        self.ns = {}

    @contextmanager
    def charge(self, name):
        start = clock()
        try:
            yield
        finally:
            self.ns[name] = self.ns.get(name, 0) + clock() - start

    def observe(self, name, call):
        def timed(*args, **kwargs):
            with self.charge(name):
                return call(*args, **kwargs)
        return timed

    async def query(self, *args):
        with self.charge(self.queries.pop(0)):
            return await self.analyzer.query(*args)


async def sample(analyzer, runner, task):
    _, app, edit, arm = task
    model = ROOT / f"contracts/changes/{app}-{edit}.ent"
    goal = APP / app / ("one" if edit == "repair" else "two") / "goal.json"
    args = dict(uri=model.as_uri(), expect=str(goal))
    queries = ["model"]
    if arm != "rebuild":
        args.update(previous=str(APP / f"submissions/{app}-ent-base/proof.ent"),
                    previousExpect=str(goal if arm == "discard" else APP / app / "base/goal.json"),
                    retain="witness" if arm == "witness" else "evidence")
        queries.append("prior")
    if edit == "repair" and arm != "discard":
        queries.append("candidate")
    probe = Probe(analyzer, queries)
    with ExitStack() as stack:
        for obj, attr, label in [(Goal, "from_file", "decode"), (change, "Evolution", "compare"),
                                 (affine, "suggest", "propose"), (obstruction, "propose", "propose"),
                                 (runner, "matches", "recheck")]:
            stack.enter_context(patch.object(obj, attr, probe.observe(label, getattr(obj, attr))))
        start = clock()
        with probe.charge("capture"):
            selection = Selection.parse(runner.review, "repair", args)
            text = bounded_read(model, "source", PLAN_LIMIT).decode("ascii")
            data = runner.capture(selection, text)
        try:
            offer = await preview(probe, runner, data, generate=True)
        except ValueError as error:
            require(arm == "discard" and "match both saved models" in str(error), str(error))
            source = None
        else:
            result = offer.describe()
            require(not result["approved"] and arm != "discard", task)
            if edit == "repair":
                proposal, = result["proposals"]
                source = proposal["proposed_sha256"]
            else:
                require(not result["proposals"] and offer.obstruction["kind"] == "conflict", task)
                source = digest(canonical(offer.obstruction) + b"\n")
        total = clock() - start
    require(not probe.queries, task)
    return dict(task=task, source=source, ns=probe.ns, total=total)


async def collect(folder, out):
    review = Review.load()
    prefix = installation(None, review)
    products = Prepared.find(review, folder, prefix)
    require(products is not None and products.native, "prepare the native analyzer first")
    analyzer = Analyzer(products)
    runner = Runner(review, prefix, None)
    with out.open("xb") as stream:
        try:
            start = clock()
            await analyzer.start()
            stream.write(canonical(dict(format="entalith.preview-study/1", review=review.identity,
                                        startup=clock() - start, native=products.native)) + b"\n")
            for task in SCHEDULE:
                stream.write(canonical(await sample(analyzer, runner, task)) + b"\n")
                stream.flush()
        finally:
            await analyzer.close()


def table(path, repairs):
    head, *samples = rows(path)
    require(head["format"] == "entalith.preview-study/1" and type(head["startup"]) is int
            and head["startup"] > 0 and head["native"] is True
            and head["review"] == checksum(ROOT / "review/inputs.toml"), "different preview setup")
    evidence = digest_trials(repairs)
    groups = {}
    require(len(samples) == len(SCHEDULE) == 80, "missing previews")
    for task, row in zip(SCHEDULE, samples, strict=True):
        number, app, edit, arm = task
        source = None if arm == "discard" else evidence[app, edit, arm][int(number)-1]["source"]
        require(row["task"] == list(task) and row["source"] == source, task)
        stages = {"capture", "decode", "model"}
        if arm != "rebuild":
            stages.update(("prior", "compare"))
        if arm != "discard":
            stages.update(("propose", "recheck"))
            if edit == "repair":
                stages.add("candidate")
        ns = row["ns"]
        require(stages == ns.keys() and all(type(v) is int and v > 0 for v in ns.values())
                and type(row["total"]) is int and sum(ns.values()) < row["total"], task)
        groups.setdefault((app, edit, arm), []).append(dict(ns, total=row["total"]))
    fields = (*COLUMNS, "total")
    result = ["| Program | Edit | Route | " + " | ".join(k.title() for k in fields) + " |",
              "| --- | --- | --- |" + " ---: |" * len(fields)]
    for key, records in sorted(groups.items()):
        values = [f"{median(r[k] for r in records)/1e6:.3f}" if k in records[0] else "—" for k in fields]
        result.append("| " + " | ".join([*key, *values]) + " |")
    return "\n".join(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path)
    parser.add_argument("--repairs", type=Path, default=HERE / "repairs.jsonl")
    parser.add_argument("--input", type=Path, default=HERE / "phases.jsonl")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.prepared:
        asyncio.run(collect(args.prepared, args.input))
    report = table(args.input, args.repairs)
    if args.check:
        require(report in (HERE / "COSTS.md").read_text(), "refresh phase table")
    print(report)
