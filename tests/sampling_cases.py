"""Mutations of one obligation at a time, including changes on both sides."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/sampling")]
from evidence import Submission
from fixtures import CASES, GOALS, image, source
from goals import Goal
from replay import digest


def goal(key="reader"):
    return Goal.from_file((GOALS / f"{key}.json").read_bytes())


@dataclass(frozen=True)
class Case:
    name: str
    item: Submission
    status: str
    depth: int
    reason: str = ""


def suite():
    wasm = image()
    for name, key, status, depth in CASES:
        yield Case(name, Submission(goal(key), source(name), wasm), status, depth)

    for name, old, new, reason in [
        ("stale-start", "take 1 at 17", "take 1 at 16", "stale epoch"),
        ("stale-resume", "resume at 17", "resume at 18", "stale epoch"),
        ("wrong-head", "take 1 at 17 owner 7 head 1", "take 1 at 17 owner 7 head 2", "wrong region"),
        ("wrong-owner", "witness 2 at 17 owner 7", "witness 2 at 17 owner 9", "belongs to owner 7"),
        ("wrong-return-id", "head 1 returned 20", "head 2 returned 20", "belongs to region"),
        ("wrong-result", "returned 20", "returned 19", "sampler returns 20"),
        ("freshness", "take 4", "take 3", "expected fresh ticket 4"),
        ("competing", "split 1 at", "take 1 at", "current lease"),
        ("sleeping", "  resume at 17;\n", "", "queue is paused"),
        ("pause-active", "cancel 3 at 17 owner 9 head 2", "pause at 17", "current lease"),
        ("double-cancel", "pause at 17;", "cancel 3 at 17 owner 9 head 2;", "no live ticket"),
        ("double-resume", "take 4 at", "resume at 17;\n  take 4 at", "already running"),
        ("aba", "narrow 4", "narrow 3", "retired or wrong ticket"),
        ("zero-split", "after 1", "after 0", "nonempty"),
        ("long-split", "after 1", "after 3", "nonempty"),
        ("group-witness", "narrow 4 at 17 owner 9 head 2 keep 2",
         "witness 4 at 17 owner 9 head 2 returned 20", "singleton"),
        ("hidden-live", "narrow 4 at 17 owner 9 head 2 keep 2", "prune 4 at 17 owner 9 head 2",
         "discard feasible"),
        ("empty-summary", "keep 2", "keep", "keep exactly [2]"),
        ("repeat-summary", "keep 2", "keep 2 2", "keep exactly [2]"),
        ("extra-summary", "keep 2", "keep 2 3", "keep exactly [2]"),
    ]:
        src = source("early")
        if src.count(old) != 1:
            raise ValueError(name)
        if name == "competing":
            src = src.replace(" after 1;", ";")
        candidate = src.replace(old, new)
        yield Case(name, Submission(goal(), candidate, wasm), "REJECTED", 1, reason)
        if name in ("wrong-result", "hidden-live"):
            yield Case(name+"-type", Submission(goal(), candidate, wasm, True), "TYPED", 4)

    def scene(name, src, obj, expect, depth, reason=""):
        return Case(name, Submission(Goal(obj), src, wasm), expect, depth, reason)

    first = source("early")
    loose = source("loose")
    yield Case("drop-possible", Submission(goal("loose"), loose.replace("keep 2 3", "keep 2"), wasm),
               "REJECTED", 1, "keep exactly [2, 3]")
    yield Case("missing-exclusion", Submission(goal("loose"), source("directed").replace(
        "using directed", "using symmetric"), wasm), "REJECTED", 1, "keep exactly [2, 3]")
    # The odd endpoints add no realizable return. The directed screen
    # used to retain rival 3 and leave this same decision open.
    widened = dict(goal("loose").description, observed=[19, 21])
    exact = source("direct").replace("12 12 ideal 48 48", "11 10 ideal 44 40")
    directional = source("directed").replace("band 20 20", "band 19 21")
    yield scene("band-direct", exact.replace("band 20 20", "band 19 21"), widened, "ACCEPTED", 2)
    yield scene("band-directed", directional, widened, "ACCEPTED", 4)
    yield scene("band-symmetric", loose.replace("band 20 20", "band 19 21"),
                widened, "OPEN", 3, "pending candidate 3")
    yield scene("band-extra", directional.replace("keep 2", "keep 2 3"),
                widened, "REJECTED", 1, "keep exactly [2]")
    odd = dict(goal("empty").description, observed=[21, 21])
    empty = source("empty").replace("band 2 2", "band 21 21").replace(
        "prune 1 at 17 owner 7 head 1;", "narrow 1 at 17 owner 7 head 1 keep;")
    yield scene("odd-empty", empty, odd, "ACCEPTED", 4)
    yield scene("odd-extra", empty.replace("keep;", "keep 1;"), odd, "REJECTED", 1, "keep exactly []")

    src = source("complete").replace("prune 6 at 17 owner 9 head 3;",
                                     "witness 6 at 17 owner 9 head 3 returned 24;")
    yield Case("not-observed", Submission(goal(), src, wasm), "REJECTED", 1, "outside the observed band")
    for n, tag in [(3, "exhausted"), (2, "no-free-cancel")]:
        yield scene(tag, first.replace("credits 6", f"credits {n}"), dict(goal().description, credits=n),
                    "REJECTED", 1, "credits spent")
    yield scene("all-dropped", source("empty").replace("prune 1 at 17 owner 7 head 1;",
                "narrow 1 at 17 owner 7 head 1 keep;"), goal("empty").description, "ACCEPTED", 4)
    # Asking a more specific question can yield a refutation before a
    # single overall decision is known. Preserve truly open requests too.
    for text, value, status, reason in [
        ("unique 11", {"unique": "11"}, "REJECTED", "bounds rule out unique 11"),
        ("conflict", "conflict", "OPEN", "pending candidate 3"),
    ]:
        yield scene("paused-" + text.replace(" ", "-"), source("paused").replace("unique 00", text),
                    dict(goal().description, decision=value), status, 3, reason)
    one = dict(goal().description, worlds=goal().description["worlds"][:1], credits=1)
    part = source("paused")
    part = part[:part.index("  world 2")] + part[part.index("}\n\nschedule"):]
    part = part[:part.index("  take")] + part[part.index("}\n\nclaim"):]
    part = part.replace("credits 6", "credits 1")
    for text, value, status, reason in [
        ("inconsistent", "inconsistent", "OPEN", "1 credit left"),
        ("unique 00", {"unique": "00"}, "OPEN", "no feasible witness"),
        ("unique 11", {"unique": "11"}, "REJECTED", "bounds rule out unique 11"),
        ("conflict", "conflict", "REJECTED", "bounds rule out conflict"),
    ]:
        yield scene("waiting-" + text.replace(" ", "-"), part.replace("unique 00", text),
                    dict(one, decision=value), status, 3, reason)
    witness = ("  take 1 at 17 owner 7 head 1;\n"
               "  witness 1 at 17 owner 7 head 1 returned 20;\n")
    yield scene("one", part.replace("}\n\nclaim", witness + "}\n\nclaim"), one, "ACCEPTED", 4)
    yield scene("zero-direct", source("direct").replace("credits 6", "credits 0"),
                dict(goal().description, credits=0), "ACCEPTED", 2)
    yield scene("zero-attempt", first.replace("credits 6", "credits 0"),
                dict(goal().description, credits=0), "REJECTED", 1, "0 credits spent")
    extra = first.replace("keep 2;", "keep 2;\n  take 5 at 17 owner 9 head 2;")
    yield Case("live-at-publish", Submission(goal(), extra, wasm), "OPEN", 3, "outstanding ticket 5")
    cancelled = extra.replace("take 5 at 17 owner 9 head 2;",
                              "take 5 at 17 owner 9 head 2;\n  cancel 5 at 17 owner 9 head 2;")
    yield Case("after-cancel", Submission(goal(), cancelled, wasm), "ACCEPTED", 4)
    for tag, x, y, u, v, expected, reason in [
        ("edge", 255, 255, 1020, 1020, "ACCEPTED", ""),
        ("code", 256, 256, 1020, 1020, "REJECTED", "outside 0..255"),
        ("square", 255, 255, 1021, 1020, "REJECTED", "outside 0..1020"),
        ("calibration", 12, 12, 50, 48, "REJECTED", "more than one quarter"),
        ("sharp", 1, 2, 3, 7, "ACCEPTED", ""),
    ]:
        obj = goal().description
        obj["worlds"][2].update(taps=[x,y], ideal=[u,v])
        src = first.replace("12 12 ideal 48 48", f"{x} {y} ideal {u} {v}")
        yield scene(tag, src, obj, expected, 4 if expected == "ACCEPTED" else 0, reason)
    dup = goal().description
    dup["worlds"][2]["id"] = 1
    yield scene("duplicate-id", first.replace("world 3", "world 1"), dup, "REJECTED", 0, "duplicate")
    yield scene("backwards", first.replace("band 20 20", "band 21 20"),
                dict(goal().description, observed=[21,20]), "REJECTED", 0, "ordered band")
    wide = goal("wide").description
    wide["decision"] = {"unique": "00"}
    yield scene("two-hits", source("conflict").replace("= conflict", "= unique 00"), wide,
                "REJECTED", 3, "conflict")
    for key, verdict, want, reason in [
        ("wide", "conflict", "ACCEPTED", ""), ("empty", "inconsistent", "ACCEPTED", ""),
        ("wide", "unique 00", "REJECTED", "feasible rival"),
        ("empty", "unique 00", "REJECTED", "inconsistent"),
        ("reader", "conflict", "REJECTED", "unique 00"),
    ]:
        obj = goal(key).description
        lo, hi = obj["observed"]
        obj["decision"] = {"unique": "00"} if verdict == "unique 00" else verdict
        src = source("direct").replace("at 17", f"at {obj['epoch']}").replace(
            "band 20 20", f"band {lo} {hi}").replace("unique 00", verdict)
        yield scene("direct-"+key+"-"+verdict.split()[0], src, obj, want,
                    2 if want == "ACCEPTED" else 1, reason)
    short = first.replace("cover(measured, path)", "cover(path, measured)")
    yield Case("swapped", Submission(goal(), short, wasm), "REJECTED", 2, "cover.calibration")
    gap = first.replace("claim path using dispatch(jobs);", "").replace("cover(measured, path)", "cover(measured)")
    yield Case("unused", Submission(goal(), gap, wasm), "INVALID", 0, "unused schedule")
    gap = first.replace("claim measured using calibrate(frame);\n", "").replace(
        "cover(measured, path)", "cover(path)")
    yield Case("uncalibrated", Submission(goal(), gap, wasm), "REJECTED", 1, "cover.calibration")
    for name, old, new, status in [
        ("other-return", "unique 00", "unique 01", "REJECTED"),
        ("world-swap", "world 2", "world 3", "REJECTED"),
        ("old-world", "world 2 at 17", "world 2 at 18", "REJECTED"),
        ("world-byte", "byte 11", "byte 00", "REJECTED"),
        ("ideal-change", "37 40", "36 40", "REJECTED"),
        ("other-band", "band 20 20", "band 20 22", "REJECTED"),
        ("extra-credits", "credits 6", "credits 7", "REJECTED"),
        ("other-export", "sample pair_mean", "sample other", "REJECTED"),
        ("bad-hex", "unique 00", "unique 0A", "INVALID"),
        ("bad-bound", "using symmetric", "using unchecked", "INVALID"),
        ("wrong-plan", "for frame", "for other", "INVALID"),
        ("other-profile", "import sampling", "import affine", "INVALID"),
        ("unknown-rule", "using resolve", "using trust", "INVALID"),
    ]:
        yield Case(name, Submission(goal(), first.replace(old, new), wasm), status, 0)
    for name, changed, why in [
        ("header", b"!" + wasm[1:], "does not decode"),
        ("changed-mask", wasm.replace(bytes.fromhex("41fe03"), bytes.fromhex("41ff03")), "decoded body"),
        ("trailing", wasm + b"\0", "does not decode"),
    ]:
        g = Goal(dict(goal().description, image_sha256=digest(changed)))
        yield Case(name, Submission(g, first, changed), "REJECTED", 0, why)

    # Largest supported population and schedule together, with u32 owner IDs.
    obj = dict(goal().description, credits=31)
    obj["worlds"] = [dict(obj["worlds"][0], id=i) for i in range(1, 17)]
    data = [f"  world {i} at 17 taps 10 10 ideal 40 40 byte 00;" for i in range(1, 17)]
    jobs = []

    def job(i, op, suffix=""):
        ticket = f"{len(jobs)//4+1} at 17 owner 4294967295 head {i}"
        jobs.extend(("  pause at 17;", "  resume at 17;",
                     f"  take {ticket};", f"  {op} {ticket}{suffix};"))

    for i in range(1, 17):
        if i < 16:
            job(i, "split", " after 1")
        job(i, "witness", " returned 20")
    src = first.replace("credits 6", "credits 31")
    src = src[:src.index("  world")] + "\n".join(data) + src[src.index("\n}"):]
    src = src[:src.index("  take")] + "\n".join(jobs) + src[src.index("\n}", src.index("  take")):]
    yield scene("limit", src, obj, "ACCEPTED", 4)
    yield scene("overflow", src.replace("\n}\n\nclaim", "\n  pause at 17;\n}\n\nclaim"),
                obj, "INVALID", 0, "124 schedule events")
    yield scene("u32", src.replace("4294967295", "4294967296", 1), obj, "INVALID", 0)
